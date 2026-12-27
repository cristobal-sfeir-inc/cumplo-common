"""Firestore client for the Cumplo database."""

from functools import cached_property

from google.cloud.firestore import Client as FirestoreClient

from cumplo_common.utils.constants import PROJECT_ID

from .deliveries import DeliveryCollection
from .users import DisabledCollection, UserCollection


class Client:
    """
    Access to the database collections.

    It connects on first use, so importing it needs no credentials.

    """

    @cached_property
    def client(self) -> FirestoreClient:
        """The underlying Firestore client."""
        return FirestoreClient(project=PROJECT_ID or None)

    @cached_property
    def users(self) -> UserCollection:
        """The active users."""
        return UserCollection(self.client)

    @cached_property
    def disabled(self) -> DisabledCollection:
        """The disabled users."""
        return DisabledCollection(self.client)

    @cached_property
    def deliveries(self) -> DeliveryCollection:
        """The alerts sent to each user."""
        return DeliveryCollection(self.client)


client = Client()
