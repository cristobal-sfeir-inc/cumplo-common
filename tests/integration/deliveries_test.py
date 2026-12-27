"""
Run against the Firestore emulator.

See `make integration`.

"""

import os
from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import pytest
import ulid
from google.cloud.firestore import Client

from cumplo_common.database.firestore.deliveries import DeliveryCollection
from cumplo_common.models import Delivery, DeliveryStatus, PublicEvent

pytestmark = pytest.mark.skipif(not os.getenv("FIRESTORE_EMULATOR_HOST"), reason="Needs the Firestore emulator")

WORKERS = 10


@pytest.fixture
def id_user() -> str:
    return str(ulid.new())


@pytest.fixture
def deliveries() -> Generator[DeliveryCollection]:
    client = Client(project="test")
    yield DeliveryCollection(client)
    client.close()


def build(now: datetime | None = None) -> Delivery:
    return Delivery.new(PublicEvent.FUNDING_REQUEST_PROMISING, 123, "channel", now=now)


def claim_at_once(deliveries: DeliveryCollection, id_user: str) -> list[Delivery]:
    with ThreadPoolExecutor(WORKERS) as executor:
        claims = list(executor.map(lambda _: deliveries.claim(id_user, build()), range(WORKERS)))
    return [claim for claim in claims if claim]


class TestDeliveryCollection:
    def test_round_trip(self, deliveries: DeliveryCollection, id_user: str) -> None:
        """Should read back exactly what was stored, with real timestamps for the expiration policy."""
        delivery = build()
        assert deliveries.claim(id_user, delivery) == delivery
        assert deliveries.get(id_user, delivery.id) == delivery

        raw = deliveries._document(id_user, delivery.id).get().to_dict()
        assert raw is not None
        assert isinstance(raw["expires_at"], datetime)

    def test_new_delivery_is_claimed_once(self, deliveries: DeliveryCollection, id_user: str) -> None:
        """Should let a single worker send a new alert."""
        assert len(claim_at_once(deliveries, id_user)) == 1

    def test_due_retry_is_claimed_once(self, deliveries: DeliveryCollection, id_user: str) -> None:
        """Should let a single worker retry a blocked alert."""
        delivery = build(now=datetime.now(UTC) - timedelta(hours=2))
        deliveries.claim(id_user, delivery)
        deliveries.update(id_user, delivery.id, lambda x: x.block(delivery.claimed_at, 1, "63049"))

        claims = claim_at_once(deliveries, id_user)
        assert [claim.attempts for claim in claims] == [2]

    def test_simultaneous_reports_are_not_lost(self, deliveries: DeliveryCollection, id_user: str) -> None:
        """Should end as delivered whatever the order of the reports."""
        delivery = build()
        deliveries.claim(id_user, delivery)
        now = datetime.now(UTC)
        changes = [
            lambda x: x.accept(now, "SM1"),
            lambda x: x.deliver(now),
            lambda x: x.accept(now),
            lambda x: x.block(now, 1, "63049"),
        ]
        with ThreadPoolExecutor(len(changes)) as executor:
            list(executor.map(lambda change: deliveries.update(id_user, delivery.id, change), changes))

        result = deliveries.get(id_user, delivery.id)
        assert result is not None
        assert result.status == DeliveryStatus.DELIVERED

    def test_users_are_independent(self, deliveries: DeliveryCollection, id_user: str) -> None:
        """Should alert each user about the same opportunity."""
        assert deliveries.claim(id_user, build())
        assert deliveries.claim(str(ulid.new()), build())

    def test_unknown_delivery(self, deliveries: DeliveryCollection, id_user: str) -> None:
        """Should return None and create nothing."""
        assert deliveries.update(id_user, "unknown", lambda x: x.deliver(datetime.now(UTC))) is None
        assert deliveries.get(id_user, "unknown") is None
