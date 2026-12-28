"""Listing domain model: everything that was open for investment at a given moment."""

from datetime import datetime

from pydantic import Field

from .base_model import BaseModel


class Listing(BaseModel):
    """
    IDs of every open funding request, including those that couldn't be read.

    It tells apart a funding request that is gone from one that is missing because of an error.

    """

    read_at: datetime = Field(...)
    ids: list[int] = Field(...)
