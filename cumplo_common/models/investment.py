"""
Orders to invest, as they travel between the service that decides and the only one that can send them.

Amounts are Chilean pesos. The IDs are the funding request's, because there's only one order for each.

"""

from datetime import datetime
from decimal import Decimal

from pydantic import Field

from .base_model import BaseModel
from .utils import StrEnum


class InvestmentStatus(StrEnum):
    """What happened to an order."""

    ACCEPTED = "accepted"  # Cumplo took it, and the investment hasn't appeared in the account yet
    CONFIRMED = "confirmed"  # The investment is in the account
    REJECTED = "rejected"  # Cumplo refused it
    BLOCKED = "blocked"  # It was never sent
    UNKNOWN = "unknown"  # It may have been invested. It must never be sent again


class InvestmentRequest(BaseModel):
    """Order to be checked again and sent once, with the terms on which it was decided."""

    id: int
    amount: int = Field(gt=0)
    entry_fee: int = Field(ge=0)
    irr: Decimal
    due_date: str
    installments: int = Field(ge=1)
    expires_at: datetime


class InvestmentResult(BaseModel):
    """What happened to an order until now."""

    id: int
    status: InvestmentStatus
    reason: str | None = None
    retryable: bool = True  # Whether it's worth requesting a blocked one again
    at: datetime
