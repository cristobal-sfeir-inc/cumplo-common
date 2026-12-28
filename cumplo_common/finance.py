"""Financial formulas shared by every service."""

from collections.abc import Sequence
from datetime import date
from typing import NamedTuple

DAYS_IN_YEAR = 365
LOWEST_RATE = -0.9999
HIGHEST_RATE = 100.0
ITERATIONS = 100


class CashFlow(NamedTuple):
    """Money that moves on a given day: negative when it's paid, positive when it's received."""

    date: date
    amount: float


def xirr(flows: Sequence[CashFlow]) -> float | None:
    """
    Calculate the yearly return of a series of dated cash flows.

    Args:
        flows (Sequence[CashFlow]): The cash flows, in any order

    Returns:
        float | None: The yearly return, where 0.1 is 10%. None when the flows don't have one, for example because
            nothing was received or everything happened on the same day

    """
    if not flows or min(x.date for x in flows) == max(x.date for x in flows):
        return None

    start = min(x.date for x in flows)
    periods = [((x.date - start).days / DAYS_IN_YEAR, x.amount) for x in flows]

    def present_value(rate: float) -> float:
        return sum(amount / (1 + rate) ** years for years, amount in periods)

    low, high = LOWEST_RATE, HIGHEST_RATE
    if present_value(low) <= 0 or present_value(high) >= 0:
        return None

    for _ in range(ITERATIONS):
        middle = (low + high) / 2
        if present_value(middle) > 0:
            low = middle
        else:
            high = middle
    return (low + high) / 2
