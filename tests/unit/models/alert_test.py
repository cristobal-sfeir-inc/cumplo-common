from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from pydantic import ValidationError

from cumplo_common.models import (
    CreatedInvestment,
    InvestmentRequest,
    InvestmentResult,
    InvestmentStatus,
    MonthlySummary,
    PrivateEvent,
    PublicEvent,
    ReceivedPayment,
)


def test_every_event_travels_as_json() -> None:
    """Should be the same after going through a topic."""
    payment = ReceivedPayment(id=1, id_credit=2, borrower="B", date=date(2027, 1, 4), received=105, profit=5, pending=0)
    summary = MonthlySummary(id=202612, profit=-5, average=None, to_receive=10, late=0)
    assert PublicEvent.PAYMENT_RECEIVED.model.model_validate(payment.json()) == payment
    read = PublicEvent("portfolio.monthly_summary").model.model_validate(summary.json())
    assert read == summary
    assert summary.month == date(2026, 12, 1)


def test_every_investment_event_travels_as_json() -> None:
    """Should be the same after going through a topic."""
    at = datetime(2027, 1, 4, 12, tzinfo=UTC)
    created = CreatedInvestment(id=1, borrower="B", amount=100_000, profit=5, days=30)
    request = InvestmentRequest(
        id=1, amount=100_000, entry_fee=0, irr=Decimal("12.5"), due_date="2027-06-01", installments=1, expires_at=at
    )
    result = InvestmentResult(id=1, status=InvestmentStatus.UNKNOWN, reason="No answer", at=at)
    for event, content in (
        (PublicEvent.INVESTMENT_CREATED, created),
        (PrivateEvent.INVESTMENT_REQUESTED, request),
        (PrivateEvent.INVESTMENT_SETTLED, result),
    ):
        assert event.model.model_validate(content.json()) == content


def test_summary_without_month() -> None:
    """Should refuse an ID that isn't a month."""
    with pytest.raises(ValidationError):
        MonthlySummary(id=12, profit=0, to_receive=0, late=0)
