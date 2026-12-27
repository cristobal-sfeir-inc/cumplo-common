"""Firestore accessor for the deliveries of each user."""

from collections.abc import Callable
from datetime import UTC, datetime
from logging import getLogger
from random import uniform
from time import sleep

from google.api_core.exceptions import Aborted, AlreadyExists, FailedPrecondition
from google.cloud.firestore import Client as FirestoreClient
from google.cloud.firestore import DocumentReference

from cumplo_common.models.delivery import Delivery
from cumplo_common.utils.constants import DELIVERIES_COLLECTION, USERS_COLLECTION

logger = getLogger(__name__)

MAX_UPDATE_ATTEMPTS = 10
MAX_BACKOFF_SECONDS = 0.2


class ConcurrentUpdateError(Exception):
    """Raised when a delivery keeps changing while it's being updated."""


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
        now = datetime.now(UTC)
        claimed = False

        def claim_if_due(current: Delivery) -> Delivery:
            nonlocal claimed
            claimed = current.is_claimable(now)  # NOTE: Reassigned if another worker wins and this runs again
            return current.claim(now)

        if existing := self.update(id_user, delivery.id, claim_if_due):
            return existing if claimed else None

        try:
            self._document(id_user, delivery.id).create(delivery.model_dump())
        except (Aborted, AlreadyExists):
            # NOTE: Nothing was written here. If the other worker fails too, the next cycle offers the alert again
            logger.info(f"Delivery {delivery.id} of user {id_user} was claimed by another worker")
            return None
        return delivery

    def update(self, id_user: str, id_delivery: str, change: Callable[[Delivery], Delivery]) -> Delivery | None:
        """
        Apply a change to a delivery, only if nobody else modified it since it was read.

        Args:
            id_user (str): The user who receives the alert
            id_delivery (str): The delivery to be updated
            change (Callable[[Delivery], Delivery]): Pure function that returns the new state, it may run more than once

        Raises:
            ConcurrentUpdateError: When other workers keep modifying the delivery

        Returns:
            Delivery | None: The resulting delivery, or None if it doesn't exist

        """
        document = self._document(id_user, id_delivery)

        for _ in range(MAX_UPDATE_ATTEMPTS):
            snapshot = document.get()
            if not (data := snapshot.to_dict()):
                return None

            current = Delivery.model_validate(data)
            updated = change(current)
            if updated == current:
                return current

            try:
                unchanged = self.client.write_option(last_update_time=snapshot.update_time)
                document.update(updated.model_dump(), option=unchanged)
            except (Aborted, FailedPrecondition):
                sleep(uniform(0, MAX_BACKOFF_SECONDS))  # noqa: S311
            else:
                return updated

        raise ConcurrentUpdateError(f"Delivery {id_delivery} of user {id_user} changed {MAX_UPDATE_ATTEMPTS} times")
