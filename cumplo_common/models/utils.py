"""Shared base enum and event utilities."""

import enum
from collections.abc import Generator
from typing import Self

from pydantic import BaseModel


class StrEnum(enum.StrEnum):
    """Case-insensitive string enum base class."""

    @classmethod
    def _missing_(cls, value: object) -> Self | None:
        """Return the enum member case insensitively."""
        if isinstance(value, str):
            for member in cls:
                if member.casefold() == value.casefold():
                    return member
        return None

    @classmethod
    def has_member(cls, value: str) -> bool:
        """Whether the enum has a member case insensitively."""
        return any(value.casefold() == item.name.casefold() for item in cls)

    @classmethod
    def members(cls) -> Generator[Self]:
        """
        Yield the enum members.

        Yields:
            Self: The enum members.

        """
        yield from cls


class Event(StrEnum):
    """Base class for domain events, associating a string value with the model of its content."""

    _name_: str
    model: type[BaseModel]

    def __new__(cls, value: str, model: type[BaseModel]) -> Self:
        """Create a new instance of the Enum with the given value and model."""
        obj = str.__new__(cls, value)
        obj._value_ = value
        obj.model = model
        return obj
