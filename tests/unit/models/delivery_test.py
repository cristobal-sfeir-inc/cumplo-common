from datetime import UTC, datetime, timedelta

import pytest

from cumplo_common.models import Delivery, DeliveryStatus, PublicEvent
from cumplo_common.models.delivery import CLAIM_LEASE, RETENTION, RETRY_DELAYS

NOW = datetime(2026, 12, 27, 12, tzinfo=UTC)
LATER = NOW + timedelta(minutes=1)
BLOCKED_BY_META = "63049"


def build(status: DeliveryStatus = DeliveryStatus.SENDING, attempts: int = 1, **changes: object) -> Delivery:
    delivery = Delivery.new(PublicEvent.FUNDING_REQUEST_PROMISING, 123, "channel", now=NOW)
    return delivery.model_copy(update={"status": status, "attempts": attempts, **changes})


class TestNew:
    def test_starts_claimed(self) -> None:
        """Should start as the first attempt of the worker that creates it."""
        delivery = build()
        assert delivery.id == "funding_request.promising-123-channel"
        assert delivery.status == DeliveryStatus.SENDING
        assert delivery.attempts == 1
        assert delivery.expires_at == NOW + RETENTION


class TestClaim:
    @pytest.mark.parametrize(
        "status",
        [DeliveryStatus.SENT, DeliveryStatus.DELIVERED, DeliveryStatus.ABANDONED, DeliveryStatus.FAILED],
    )
    def test_finished_deliveries_are_never_claimed(self, status: DeliveryStatus) -> None:
        """Should not send again an alert that was sent or can't be sent."""
        delivery = build(status)
        assert not delivery.is_claimable(NOW + timedelta(days=30))
        assert delivery.claim(NOW + timedelta(days=30)) is delivery

    def test_active_claim_is_respected(self) -> None:
        """Should leave a delivery alone while another worker is sending it."""
        assert not build().is_claimable(NOW + CLAIM_LEASE - timedelta(seconds=1))

    def test_expired_claim_is_taken_over(self) -> None:
        """Should retry when the worker died before recording the result."""
        delivery = build().claim(NOW + CLAIM_LEASE)
        assert delivery.status == DeliveryStatus.SENDING
        assert delivery.attempts == 2
        assert delivery.claimed_at == NOW + CLAIM_LEASE

    def test_released_delivery_keeps_its_attempt(self) -> None:
        """Should not spend an attempt when nothing reached the provider."""
        delivery = build().release(LATER)
        assert delivery.status == DeliveryStatus.PENDING
        assert delivery.claim(LATER).attempts == 1

    def test_blocked_delivery_waits(self) -> None:
        """Should be claimable only when its next attempt is due."""
        delivery = build().block(NOW, 1, BLOCKED_BY_META)
        assert not delivery.is_claimable(NOW + RETRY_DELAYS[0] - timedelta(seconds=1))

        retried = delivery.claim(NOW + RETRY_DELAYS[0])
        assert retried.attempts == 2
        assert retried.next_attempt_at is None
        assert retried.error_code is None


class TestBlock:
    def test_retries_after_one_and_four_hours_then_stops(self) -> None:
        """Should send three times at most."""
        first = build().accept(NOW, "SM1").block(NOW, 1, BLOCKED_BY_META)
        assert first.next_attempt_at == NOW + timedelta(hours=1)

        now = NOW + timedelta(hours=1)
        second = first.claim(now).accept(now, "SM2").block(now, 2, BLOCKED_BY_META)
        assert second.next_attempt_at == now + timedelta(hours=4)

        now += timedelta(hours=4)
        third = second.claim(now).accept(now, "SM3").block(now, 3, BLOCKED_BY_META)
        assert third.status == DeliveryStatus.ABANDONED
        assert not third.is_claimable(now + timedelta(days=30))

    def test_report_of_a_previous_attempt_is_ignored(self) -> None:
        """Should not block the current attempt because of a late report."""
        delivery = build(attempts=2)
        assert delivery.block(LATER, 1, BLOCKED_BY_META) is delivery
        assert delivery.fail(LATER, 1, "63024") is delivery

    @pytest.mark.parametrize("status", [status for status in DeliveryStatus if status not in {"sending", "sent"}])
    def test_only_applies_in_flight(self, status: DeliveryStatus) -> None:
        """Should ignore repeated and out-of-order reports."""
        delivery = build(status)
        assert delivery.block(LATER, 1, BLOCKED_BY_META) is delivery
        assert delivery.fail(LATER, 1, "63024") is delivery


class TestAcceptAndDeliver:
    def test_delivered_is_final(self) -> None:
        """Should never move a delivered alert backwards."""
        delivery = build(DeliveryStatus.DELIVERED)
        assert delivery.accept(LATER, "SM1") is delivery
        assert delivery.block(LATER, 1, BLOCKED_BY_META) is delivery
        assert delivery.fail(LATER, 1, "63024") is delivery
        assert delivery.release(LATER) is delivery
        assert delivery.deliver(LATER) is delivery

    @pytest.mark.parametrize("status", [status for status in DeliveryStatus if status != "delivered"])
    def test_delivered_wins_from_any_status(self, status: DeliveryStatus) -> None:
        """Should trust that the alert arrived, whatever was recorded before."""
        assert build(status).deliver(LATER).status == DeliveryStatus.DELIVERED

    def test_accept_keeps_a_known_provider_id(self) -> None:
        """Should not lose the provider ID when a report arrives without it."""
        assert build().accept(NOW, "SM1").accept(LATER).provider_id == "SM1"

    def test_accept_after_a_quick_block_is_ignored(self) -> None:
        """Should keep the block when its report arrives before the worker records the send."""
        delivery = build().block(NOW, 1, BLOCKED_BY_META)
        assert delivery.accept(LATER, "SM1") is delivery
