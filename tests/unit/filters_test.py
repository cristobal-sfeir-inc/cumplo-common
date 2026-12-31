from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

import pytest
import ulid

from cumplo_common.filters import matches
from cumplo_common.models import FilterConfiguration, FundingRequest

GROUP = {"amount": 0, "count": 0}
PORTFOLIO = dict.fromkeys(("cured", "active", "overdue", "on_time", "delinquent"), GROUP)


def build(payments: list[tuple[datetime, int]], *, days: int = 365, unit: str = "DAY", fee: int = 0) -> FundingRequest:
    installments = [{"amount": x, "capital": x, "exit_fee": 0, "interest": 0, "date": date} for date, x in payments]
    return FundingRequest.model_validate({
        "id": 1,
        "amount": 5_000_000,
        "irr": 10,
        "due_date": "2027-01-01",
        "raised_amount": 0,
        "maximum_investment": 5_000_000,
        "investors": 0,
        "raised_percentage": 0,
        "credit_type": "FACTORING",
        "simulation": {"exit_fee": 0, "upfront_fee": fee, "net_returns": 0, "installments": installments},
        "duration": {"unit": unit, "value": days},
        "borrower": {"portfolio": PORTFOLIO},
        "currency": "CLP",
    })


def configure(**values: Any) -> FilterConfiguration:
    return FilterConfiguration.model_validate({"id": str(ulid.new()), "name": "Test", **values})


ONE_PAYMENT = build([(datetime(2027, 1, 1, tzinfo=UTC), 1_100_000)])


class TestNetAnnualReturn:
    def test_one_payment(self) -> None:
        """Should be the plain yearly return."""
        assert ONE_PAYMENT.net_annual_return == Decimal("0.1000")

    def test_upfront_fee_reduces_it(self) -> None:
        """Should count the upfront fee as part of what is paid."""
        with_fee = build([(datetime(2027, 1, 1, tzinfo=UTC), 1_100_000)], fee=10_000)
        assert with_fee.net_annual_return == Decimal("0.0891")

    def test_early_capital_raises_it(self) -> None:
        """Should be higher when part of the same money comes back earlier."""
        early = build([(datetime(2026, 7, 1, tzinfo=UTC), 550_000), (datetime(2027, 1, 1, tzinfo=UTC), 550_000)])
        assert early.net_annual_return
        assert early.net_annual_return > Decimal("0.13")

    def test_months(self) -> None:
        """Should count calendar months when the term is in months."""
        assert build([(datetime(2027, 1, 1, tzinfo=UTC), 1_100_000)], days=12, unit="MONTH").net_annual_return == (
            Decimal("0.1000")
        )

    def test_unknown(self) -> None:
        """Should be unknown without installments, and stay out of the published event."""
        unknown = build([])
        assert unknown.net_annual_return is None
        assert "net_annual_return" not in unknown.json()

    def test_survives_an_event(self) -> None:
        """Should be the same after being published and read again."""
        assert FundingRequest.model_validate(ONE_PAYMENT.json()).net_annual_return == ONE_PAYMENT.net_annual_return


class TestMonthlyNetReturn:
    @pytest.mark.parametrize(
        ("received", "expected"),
        [(1_100_000, "0.0080"), (1_199_900, "0.0153"), (1_000_000, "0"), (900_000, "-0.0087"), (1_000, "-0.4377")],
    )
    def test_from_the_yearly_one(self, received: int, expected: str) -> None:
        """Should give the yearly return when it's compounded for twelve months, even with losses."""
        assert build([(datetime(2027, 1, 1, tzinfo=UTC), received)]).monthly_net_return == Decimal(expected)

    def test_unknown(self) -> None:
        """Should be unknown when the yearly one is."""
        assert build([]).monthly_net_return is None
        assert "monthly_net_return" not in build([]).json()


class TestMatches:
    @pytest.mark.parametrize(("minimum", "expected"), [("0.0079", True), ("0.008", True), ("0.0081", False)])
    def test_minimum_net_return(self, minimum: str, expected: bool) -> None:
        """Should include the exact limit and exclude what is below it."""
        assert matches(configure(minimum_monthly_net_return=minimum), ONE_PAYMENT) is expected

    def test_old_name_still_applies(self) -> None:
        """Should never lose a limit that was saved with the old name."""
        assert matches(configure(minimum_monthly_profit_rate="0.008"), ONE_PAYMENT)
        assert not matches(configure(minimum_monthly_profit_rate="0.0081"), ONE_PAYMENT)

    def test_unknown_net_return(self) -> None:
        """Should exclude an unknown return only when a minimum is asked for."""
        assert matches(configure(), build([]))
        assert not matches(configure(minimum_monthly_net_return=0), build([]))

    def test_every_condition_is_needed(self) -> None:
        """Should reject a funding request that fails a single condition."""
        assert matches(configure(minimum_amount=5_000_000, maximum_duration=365), ONE_PAYMENT)
        assert not matches(configure(minimum_amount=5_000_000, maximum_duration=364), ONE_PAYMENT)
