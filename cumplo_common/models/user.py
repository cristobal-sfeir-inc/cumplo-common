"""User domain model with balance and session sub-models."""

# mypy: disable-error-code="misc, call-overload"

from datetime import UTC, datetime

import arrow
import ulid
from pydantic import Field, field_validator

from cumplo_common.utils.constants import BALANCE_EXPIRATION_MINUTES

from .base_model import BaseModel
from .channel import ChannelConfigurationType
from .credentials import Credentials
from .filter_configuration import FilterConfiguration
from .session import Session


class Balance(BaseModel):
    """User cash balance with expiry tracking."""

    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    amount: int = Field()

    @property
    def has_expired(self) -> bool:
        """Check if the balance has expired."""
        return arrow.get(self.updated_at).shift(minutes=BALANCE_EXPIRATION_MINUTES) < arrow.utcnow()


class User(BaseModel):
    """Cumplo platform user with preferences, and credentials."""

    id: ulid.ULID = Field(...)
    api_key: str = Field(..., repr=False)
    email: str = Field(..., repr=False)
    is_admin: bool = Field(default=False)
    name: str = Field(..., max_length=30)
    credentials: Credentials | None = Field(None)

    filters: dict[str, FilterConfiguration] = Field(default_factory=dict)
    channels: dict[str, ChannelConfigurationType] = Field(default_factory=dict)

    balance: Balance | None = Field(None)
    session: Session | None = Field(None)

    @field_validator("id", mode="before")
    @classmethod
    def _format_id(cls, value: str) -> ulid.ULID:
        """Format the ID field as an ULID object."""
        return value if isinstance(value, ulid.ULID) else ulid.parse(value)
