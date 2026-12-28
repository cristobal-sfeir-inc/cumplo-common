"""
What somebody has at Cumplo, for the services that decide without seeing the account.

Amounts are Chilean pesos.

"""

from datetime import datetime

from pydantic import Field

from .base_model import BaseModel


class Holding(BaseModel):
    """Capital that hasn't been returned from one investment."""

    id_funding_request: int
    borrower: str
    payer: str | None = None
    capital: int = Field(ge=0)


class Holdings(BaseModel):
    """Available money and open investments at a given moment."""

    as_of: datetime
    reconciled: bool  # Whether the investments add up to what Cumplo reports
    balance: int
    investments: list[Holding] = Field(default_factory=list)
