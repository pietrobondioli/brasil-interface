# Copyright 2023-2026 Pietro Bondioli
"""JSON to records and records to JSON, for the eval adapter (C-NAME-5)."""

import dataclasses
import re
from collections.abc import Callable, Sequence
from typing import Any, cast


def snake(name: str) -> str:
    """Return a lowerCamel name as snake_case: `pixKey` gives `pix_key`."""
    return re.sub(r"[A-Z]", lambda m: "_" + m.group(0).lower(), name)


def camel(name: str) -> str:
    """Return a snake_case name as lowerCamel: `pix_key` gives `pixKey`."""
    head, *rest = name.split("_")
    return head + "".join(part.capitalize() for part in rest)


def record[T](cls: Callable[..., T], value: object) -> T:
    """Return the record of a JSON object, or the value itself when it is not one."""
    if not isinstance(value, dict):
        return cast("T", value)
    return cls(**{snake(k): v for k, v in cast("dict[str, Any]", value).items()})


def to_json(value: object) -> object:
    """Turn records into lowerCamel objects and tuples into lists."""
    if dataclasses.is_dataclass(value):
        return {camel(f.name): to_json(getattr(value, f.name)) for f in dataclasses.fields(value)}
    if isinstance(value, tuple | list):
        return [to_json(v) for v in cast("Sequence[object]", value)]
    return value
