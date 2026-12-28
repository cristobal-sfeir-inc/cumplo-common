from datetime import date, timedelta
from itertools import starmap
from random import Random

import pytest

from cumplo_common.finance import CashFlow, xirr

START = date(2026, 1, 1)


def flows(*items: tuple[int, float]) -> list[CashFlow]:
    return [CashFlow(START + timedelta(days=days), amount) for days, amount in items]


class TestXirr:
    @pytest.mark.parametrize(
        ("items", "expected"),
        [
            ([(0, -1000), (365, 1100)], 0.1),
            ([(0, -1000), (365, 1000)], 0.0),
            ([(0, -1000), (365, 500)], -0.5),
            ([(0, -1000), (730, 1210)], 0.1),
            ([(365, 1100), (0, -1000)], 0.1),
        ],
    )
    def test_known_returns(self, items: list[tuple[int, float]], expected: float) -> None:
        """Should match returns that can be worked out by hand, in any order."""
        assert xirr(flows(*items)) == pytest.approx(expected, abs=1e-9)

    def test_spreadsheet_example(self) -> None:
        """Should match the example in the documentation of Excel's XIRR."""
        dates = [date(2008, 1, 1), date(2008, 3, 1), date(2008, 10, 30), date(2009, 2, 15), date(2009, 4, 1)]
        amounts = [-10000, 2750, 4250, 3250, 2750]
        example = list(starmap(CashFlow, zip(dates, amounts, strict=True)))
        assert xirr(example) == pytest.approx(0.373362535, abs=1e-7)

    @pytest.mark.parametrize(
        "items",
        [[], [(0, -1000)], [(0, -1000), (0, 1100)], [(0, -1000), (30, 0)], [(0, -1000), (30, -5)], [(0, 5), (9, 5)]],
    )
    def test_without_return(self, items: list[tuple[int, float]]) -> None:
        """Should return nothing when the flows have no yearly return."""
        assert xirr(flows(*items)) is None

    def test_result_cancels_the_flows(self) -> None:
        """Should always find the rate that makes the flows worth nothing."""
        random = Random(1)  # noqa: S311
        for _ in range(500):
            payments = [(random.randint(1, 900), random.uniform(1, 900)) for _ in range(random.randint(1, 12))]
            generated = flows((0, -random.uniform(100, 5000)), *payments)
            if (rate := xirr(generated)) is None:
                continue
            value = sum(x.amount / (1 + rate) ** ((x.date - START).days / 365) for x in generated)
            assert value == pytest.approx(0, abs=0.01)
