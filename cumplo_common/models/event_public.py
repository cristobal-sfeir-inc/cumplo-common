"""Public event definitions."""

from cumplo_common.models.alert import CreatedInvestment, MonthlySummary, ReceivedPayment
from cumplo_common.models.funding_request import FundingRequest

from .utils import Event


class PublicEvent(Event):
    """Events that can be publicly consumed."""

    FUNDING_REQUEST_PROMISING = "funding_request.promising", FundingRequest
    INVESTMENT_CREATED = "investment.created", CreatedInvestment
    PAYMENT_RECEIVED = "payment.received", ReceivedPayment
    PORTFOLIO_MONTHLY_SUMMARY = "portfolio.monthly_summary", MonthlySummary
