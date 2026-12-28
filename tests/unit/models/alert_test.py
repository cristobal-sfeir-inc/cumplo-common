from datetime import date

import pytest
from pydantic import ValidationError

from cumplo_common.models import MonthlySummary, PublicEvent, ReceivedPayment


def test_every_event_travels_as_json() -> None:
    """Should be the same after going through a topic."""
    payment = ReceivedPayment(
        id=1, id_credit=2, borrower="B", date=date(2027, 1, 4), received=105, profit=5, pending=0
    )
    summary = MonthlySummary(id=202612, profit=-5, average=None, to_receive=10, late=0)
    assert PublicEvent.PAYMENT_RECEIVED.model.model_validate(payment.json()) == payment
    read = PublicEvent("portfolio.monthly_summary").model.model_validate(summary.json())
    assert read == summary
    assert summary.month == date(2026, 12, 1)


def test_summary_without_month() -> None:
    """Should refuse an ID that isn't a month."""
    with pytest.raises(ValidationError):
        MonthlySummary(id=12, profit=0, to_receive=0, late=0)
