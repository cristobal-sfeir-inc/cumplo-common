"""Listing domain model: everything that Cumplo listed at a given moment."""

from datetime import datetime

from pydantic import Field

from .base_model import BaseModel


class Listing(BaseModel):
    """
    IDs of every listed funding request, including those that couldn't be read.

    It tells apart a funding request that was withdrawn from one that was funded or that is missing because of an error.

    """

    read_at: datetime = Field(...)
    open: list[int] = Field(...)
    funded: list[int] = Field(...)
