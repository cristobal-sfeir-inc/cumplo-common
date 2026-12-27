"""Firestore accessor for the deliveries of each user."""

from collections.abc import Callable
from datetime import UTC, datetime
from logging import getLogger

from google.api_core.exceptions import Aborted, AlreadyExists
from google.cloud.firestore import Client as FirestoreClient
from google.cloud.firestore import DocumentReference, Transaction, transactional

from cumplo_common.models.delivery import Delivery
from cumplo_common.utils.constants import DELIVERIES_COLLECTION, USERS_COLLECTION

logger = getLogger(__name__)

MAX_TRANSACTION_ATTEMPTS = 10


class DeliveryCollection:
    """
    Accessor for users/{id_user}/deliveries.

    Deliveries live outside the user document because saving a user's settings rewrites that whole document.

    """

    def __init__(self, client: FirestoreClient) -> None:
        self.client = client

    def _document(self, id_user: str, id_delivery: str) -> DocumentReference:
        """Get the reference of a delivery."""
        user = self.client.collection(USERS_COLLECTION).document(id_user)
        return user.collection(DELIVERIES_COLLECTION).document(id_delivery)

    def get(self, id_user: str, id_delivery: str) -> Delivery | None:
        """Get a delivery, or None if it doesn't exist."""
        data = self._document(id_user, id_delivery).get().to_dict()
        return Delivery.model_validate(data) if data else None

    def claim(self, id_user: str, delivery: Delivery) -> Delivery | None:
        """
        Claim a delivery so only one worker attempts it.

        Args:
            id_user (str): The user who receives the alert
            delivery (Delivery): The delivery, as if it were its first attempt

        Returns:
            Delivery | None: The claimed delivery, or None if there is nothing to send

        """
        try:
            # NOTE: Most calls are about alerts already sent, so a plain read avoids locking the document
            if not (existing := self.get(id_user, delivery.id)):
                self._document(id_user, delivery.id).create(delivery.model_dump())
                return delivery

            return self._claim_existing(id_user, existing) if existing.is_claimable(datetime.now(UTC)) else None

        except (Aborted, AlreadyExists):
            logger.info(f"Delivery {delivery.id} of user {id_user} was claimed by another worker")
            return None

    def _claim_existing(self, id_user: str, delivery: Delivery) -> Delivery | None:
        """Claim a delivery that was attempted before, unless another worker does it first."""
        now = datetime.now(UTC)
        claimed = False

        def claim(current: Delivery) -> Delivery:
            nonlocal claimed
            claimed = current.is_claimable(now)  # NOTE: Reassigned on every transaction retry
            return current.claim(now)

        result = self.update(id_user, delivery.id, claim)
        return result if claimed else None

    def update(self, id_user: str, id_delivery: str, change: Callable[[Delivery], Delivery]) -> Delivery | None:
        """
        Apply a change to a delivery atomically.

        Args:
            id_user (str): The user who receives the alert
            id_delivery (str): The delivery to be updated
            change (Callable[[Delivery], Delivery]): Pure function that returns the new state, it may run more than once

        Returns:
            Delivery | None: The resulting delivery, or None if it doesn't exist

        """
        document = self._document(id_user, id_delivery)

        @transactional
        def run(transaction: Transaction) -> Delivery | None:
            data = document.get(transaction=transaction).to_dict()
            if not data:
                return None

            current = Delivery.model_validate(data)
            updated = change(current)
            if updated != current:
                transaction.set(document, updated.model_dump())
            return updated

        return run(self.client.transaction(max_attempts=MAX_TRANSACTION_ATTEMPTS))
