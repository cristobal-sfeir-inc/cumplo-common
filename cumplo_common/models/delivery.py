"""Delivery domain model: one alert sent to one user through one channel."""

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from typing import Self

from pydantic import Field, PositiveInt

from .base_model import BaseModel
from .event_public import PublicEvent
from .utils import StrEnum

CLAIM_LEASE = timedelta(minutes=10)
RETENTION = timedelta(days=180)
RETRY_DELAYS: Sequence[timedelta] = (timedelta(hours=1), timedelta(hours=4))


class DeliveryStatus(StrEnum):
    """Stages of a delivery."""

    PENDING = "pending"  # Nothing was sent, it can be claimed right away
    SENDING = "sending"  # Claimed by a worker
    SENT = "sent"  # Accepted by the provider
    DELIVERED = "delivered"  # Reached the user
    BLOCKED = "blocked"  # Rejected for now, waiting for its next attempt
    ABANDONED = "abandoned"  # Rejected on every attempt
    FAILED = "failed"  # Can't be delivered, no attempt would work


IN_FLIGHT = frozenset({DeliveryStatus.SENDING, DeliveryStatus.SENT})


class Delivery(BaseModel):
    """
    Record of an alert sent to a user through a channel.

    Transitions return a new instance and never touch the original. A transition that doesn't apply returns an equal
    delivery, so late, repeated or out-of-order reports are harmless.

    """

    id: str = Field(...)
    event: PublicEvent = Field(...)
    content_id: int = Field(...)
    channel_id: str = Field(...)
    status: DeliveryStatus = Field(default=DeliveryStatus.SENDING)
    attempts: PositiveInt = Field(default=1)
    provider_id: str | None = Field(default=None)
    error_code: str | None = Field(default=None)
    claimed_at: datetime = Field(...)
    updated_at: datetime = Field(...)
    next_attempt_at: datetime | None = Field(default=None)
    expires_at: datetime = Field(...)

    @staticmethod
    def build_id(event: PublicEvent, content_id: int, channel_id: str) -> str:
        """Build the ID that makes a delivery unique for a user."""
        return f"{event.value}-{content_id}-{channel_id}"

    @classmethod
    def new(cls, event: PublicEvent, content_id: int, channel_id: str, now: datetime | None = None) -> Self:
        """Create a delivery claimed for its first attempt."""
        now = now or datetime.now(UTC)
        return cls(
            id=cls.build_id(event, content_id, channel_id),
            event=event,
            content_id=content_id,
            channel_id=channel_id,
            claimed_at=now,
            updated_at=now,
            expires_at=now + RETENTION,
        )

    def is_claimable(self, now: datetime) -> bool:
        """Check whether a worker may attempt this delivery."""
        match self.status:
            case DeliveryStatus.PENDING:
                return True
            case DeliveryStatus.BLOCKED:
                return self.next_attempt_at is not None and self.next_attempt_at <= now
            case DeliveryStatus.SENDING:
                # NOTE: The worker died before recording the result
                return self.claimed_at + CLAIM_LEASE <= now
            case _:
                return False

    def claim(self, now: datetime) -> Self:
        """Take the delivery for another attempt."""
        if not self.is_claimable(now):
            return self

        # NOTE: A pending delivery never reached the provider, so its attempt is still unused
        attempts = self.attempts if self.status == DeliveryStatus.PENDING else self.attempts + 1
        return self._transition(
            now,
            status=DeliveryStatus.SENDING,
            attempts=attempts,
            claimed_at=now,
            provider_id=None,
            error_code=None,
            next_attempt_at=None,
        )

    def release(self, now: datetime) -> Self:
        """Give the delivery back after an attempt that never reached the provider."""
        if self.status != DeliveryStatus.SENDING:
            return self
        return self._transition(now, status=DeliveryStatus.PENDING)

    def accept(self, now: datetime, provider_id: str | None = None) -> Self:
        """Record that the provider accepted the message."""
        if self.status not in IN_FLIGHT:
            return self
        return self._transition(now, status=DeliveryStatus.SENT, provider_id=provider_id or self.provider_id)

    def deliver(self, now: datetime) -> Self:
        """
        Record that the message reached the user.

        This is final and valid for any attempt.

        """
        if self.status == DeliveryStatus.DELIVERED:
            return self
        return self._transition(now, status=DeliveryStatus.DELIVERED, error_code=None, next_attempt_at=None)

    def block(self, now: datetime, attempt: int, error_code: str) -> Self:
        """Record a temporary rejection and schedule the next attempt, if any is left."""
        if self.status not in IN_FLIGHT or attempt != self.attempts:
            return self

        if self.attempts > len(RETRY_DELAYS):
            return self._transition(now, status=DeliveryStatus.ABANDONED, error_code=error_code)

        next_attempt_at = now + RETRY_DELAYS[self.attempts - 1]
        return self._transition(
            now, status=DeliveryStatus.BLOCKED, error_code=error_code, next_attempt_at=next_attempt_at
        )

    def fail(self, now: datetime, attempt: int, error_code: str) -> Self:
        """Record a rejection that no other attempt would solve."""
        if self.status not in IN_FLIGHT or attempt != self.attempts:
            return self
        return self._transition(now, status=DeliveryStatus.FAILED, error_code=error_code)

    def _transition(self, now: datetime, **changes: object) -> Self:
        """Return a copy with the given changes."""
        return self.model_copy(update={**changes, "updated_at": now})
