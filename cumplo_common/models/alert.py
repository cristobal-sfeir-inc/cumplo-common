"""
Contents of the alerts about a person's own portfolio.

Amounts are Chilean pesos. The IDs make each alert unique, so that it's sent only once.

"""

from datetime import date

from pydantic import Field

from .base_model import BaseModel


class ReceivedPayment(BaseModel):
    """Money received from a credit."""

    id: int
    id_credit: int
    borrower: str
    date: date
    received: int
    profit: int  # After fees
    pending: int = Field(ge=0)  # Capital of the credit that hasn't been returned


class CreatedInvestment(BaseModel):
    """New investment in the account, whoever made it."""

    id: int  # Of the credit, because somebody can invest twice in the same funding request
    borrower: str
    amount: int = Field(gt=0)
    profit: int  # Expected, after every fee
    days: int = Field(ge=0)  # Until the last payment


class MonthlySummary(BaseModel):
    """What somebody earned in a month, and what they're owed."""

    id: int = Field(ge=200_001, le=999_912)  # Year and month, such as 202611
    profit: int
    average: int | None = None  # Of every complete month since the first credit
    to_receive: int = Field(ge=0)
    late: int = Field(ge=0)

    @property
    def month(self) -> date:
        """First day of the month."""
        return date(self.id // 100, self.id % 100, 1)
