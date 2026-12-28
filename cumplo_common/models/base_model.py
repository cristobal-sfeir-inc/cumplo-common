"""Abstract base model shared across all domain models."""

from abc import ABC
from json import loads
from typing import Any

import pydantic
from pydantic import ConfigDict
from ulid import ULID


class BaseModel(pydantic.BaseModel, ABC):
    """Base class for all models in the project."""

    model_config = ConfigDict(
        arbitrary_types_allowed=True,
        str_strip_whitespace=True,
        json_encoders={ULID: str},
        validate_assignment=True,
        validate_default=True,
    )

    def __hash__(self) -> int:
        """Return hash based on non-id field values."""
        return hash(self.model_dump_json(exclude={"id"}, exclude_none=True))

    def __str__(self) -> str:
        """Return JSON string representation, without the fields declared with `repr=False`."""
        return self.model_dump_json(exclude_none=True, exclude=_find_hidden(self))

    def __repr__(self) -> str:
        """Return JSON string representation, without the fields declared with `repr=False`."""
        return str(self)

    def __eq__(self, other: object) -> bool:
        """Return True if hashes match."""
        return self.__hash__() == other.__hash__()

    def json(self, *args: Any, **kwargs: Any) -> dict:  # type: ignore[override]
        """
        Return the model as a JSON parsed dict.

        Returns:
            dict:JSON parsed dict representation of the model

        """
        return loads(self.model_dump_json(*args, **kwargs, exclude_none=True))


def _find_hidden(value: Any) -> dict[Any, Any]:
    """Find the fields declared with `repr=False`, at any depth, so that printing a model never reveals them."""
    if isinstance(value, pydantic.BaseModel):
        fields = type(value).model_fields.items()
        children = {name: True if not field.repr else _find_hidden(getattr(value, name)) for name, field in fields}
    elif isinstance(value, dict):
        children = {key: _find_hidden(item) for key, item in value.items()}
    elif isinstance(value, list | tuple):
        children = {index: _find_hidden(item) for index, item in enumerate(value)}
    else:
        return {}
    return {key: hidden for key, hidden in children.items() if hidden}
