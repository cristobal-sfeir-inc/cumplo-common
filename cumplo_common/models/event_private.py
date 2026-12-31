"""Internal (private) event definitions."""

from cumplo_common.models.funding_request import FundingRequest
from cumplo_common.models.holdings import Holdings
from cumplo_common.models.investment import InvestmentRequest, InvestmentResult
from cumplo_common.models.listing import Listing
from cumplo_common.models.user import User

from .utils import Event


class PrivateEvent(Event):
    """Events that can only be consumed internally."""

    # Events
    FUNDING_REQUEST_LISTED = "funding_request.listed", Listing
    FUNDING_REQUEST_AVAILABLE = "funding_request.available", FundingRequest
    FUNDING_REQUEST_PROMISING = "funding_request.promising", FundingRequest

    PORTFOLIO_UPDATED = "portfolio.updated", Holdings
    INVESTMENT_SETTLED = "investment.settled", InvestmentResult

    USER_NOTIFICATIONS_UPDATED = "user.notifications.updated", User
    USER_CREDENTIALS_UPDATED = "user.credentials.updated", User
    USER_CHANNELS_UPDATED = "user.channels.updated", User
    USER_FILTERS_UPDATED = "user.filters.updated", User
    USER_DELETED = "user.deleted", User

    # Commands
    FUNDING_REQUEST_FILTER = "funding_request.filter", FundingRequest
    INVESTMENT_REQUESTED = "investment.requested", InvestmentRequest
