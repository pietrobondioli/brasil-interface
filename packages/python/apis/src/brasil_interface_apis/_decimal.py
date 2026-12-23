# Copyright 2023-2026 Pietro Bondioli
"""Short decimals and counts of JSON numbers, for the bcb packages (bcbPtax.R4, bcbFocus.R3)."""

import re
from typing import Final

from brasil_interface_apis.http import JsonNumber, field_of, mismatch

_DECIMAL: Final = re.compile(r"-?[0-9]+(?:\.[0-9]+)?")
_DIGITS: Final = re.compile(r"[0-9]+")
MAX_COUNT: Final = 2**53 - 1  # bcbFocus.R3


def decimal_of(fn: str, raw: dict[str, object], name: str) -> str:
    """Return a JSON number as short decimal text, with no exponent."""
    value = field_of(fn, raw, name)
    if type(value) is int:
        return str(value)
    if not isinstance(value, JsonNumber) or _DECIMAL.fullmatch(value.text) is None:
        raise mismatch(fn)
    text = value.text
    return text.rstrip("0").rstrip(".") if "." in text else text


def count_of(fn: str, raw: dict[str, object], name: str) -> int:
    """Return a count, a whole number from 0 to 2^53 - 1, so 118.0 is 118."""
    text = decimal_of(fn, raw, name)
    if _DIGITS.fullmatch(text) is None or int(text) > MAX_COUNT:
        raise mismatch(fn)
    return int(text)
