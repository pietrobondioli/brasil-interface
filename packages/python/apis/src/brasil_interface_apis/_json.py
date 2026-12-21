# Copyright 2023-2026 Pietro Bondioli
"""Records to JSON for the eval adapter (C-NAME-5)."""

import dataclasses
from typing import TYPE_CHECKING, cast

if TYPE_CHECKING:
    from collections.abc import Sequence


def camel(name: str) -> str:
    """Return a snake_case name as lowerCamel: `class_code` gives `classCode`."""
    head, *rest = name.split("_")
    return head + "".join(part.capitalize() for part in rest)


def to_json(value: object) -> object:
    """Turn records into lowerCamel objects (C-NAME-5) and tuples into lists."""
    if dataclasses.is_dataclass(value):
        return {camel(f.name): to_json(getattr(value, f.name)) for f in dataclasses.fields(value)}
    if isinstance(value, tuple | list):
        return [to_json(v) for v in cast("Sequence[object]", value)]
    return value
