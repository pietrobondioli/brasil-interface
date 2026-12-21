# Copyright 2023-2026 Pietro Bondioli
"""JSON to records and records to JSON, for the eval adapter (C-NAME-5)."""

import dataclasses
import inspect
import re
from typing import TYPE_CHECKING, Any, cast

from brasil_interface.errors import bad_argument

if TYPE_CHECKING:
    from collections.abc import Sequence


def snake(name: str) -> str:
    """Return a lowerCamel name as snake_case: `pixKey` gives `pix_key`."""
    return re.sub(r"[A-Z]", lambda m: "_" + m.group(0).lower(), name)


def camel(name: str) -> str:
    """Return a snake_case name as lowerCamel: `pix_key` gives `pixKey`."""
    head, *rest = name.split("_")
    return head + "".join(part.capitalize() for part in rest)


def record[T](fn: str, cls: type[T], value: object) -> T:
    """Return the record of a JSON object, or the value itself when it is not one.

    A key the record does not declare is invalid_argument (C-OPT-1).
    """
    if not isinstance(value, dict):
        return cast("T", value)
    given = cast("dict[str, Any]", value)
    declared = {camel(name) for name in inspect.signature(cls).parameters}
    for key in given:
        if key not in declared:
            raise bad_argument(fn, key, f"unknown field {key}")
    return cls(**{snake(k): v for k, v in given.items()})


def to_json(value: object) -> object:
    """Turn records into lowerCamel objects and tuples into lists."""
    if dataclasses.is_dataclass(value):
        return {camel(f.name): to_json(getattr(value, f.name)) for f in dataclasses.fields(value)}
    if isinstance(value, tuple | list):
        return [to_json(v) for v in cast("Sequence[object]", value)]
    return value
