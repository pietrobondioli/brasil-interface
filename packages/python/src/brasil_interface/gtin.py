# Copyright 2023-2026 Pietro Bondioli
"""GTIN: GTIN-8, 12, 13 or 14 digits with a check digit (gtin.R1 to gtin.R5)."""

import re
from dataclasses import dataclass
from typing import Final

from brasil_interface._digits import char_value
from brasil_interface._normalise import Shape, canonical, canonical_or_raise
from brasil_interface.errors import BrasilInterfaceError, ErrorKind

__all__ = [
    "GtinInfo",
    "get_info",
    "is_valid",
]

_SHAPE: Final = Shape(
    separators=" ",
    pattern=re.compile(r"[0-9]{8}|[0-9]{12,14}"),
    rule="gtin.R1",
)


@dataclass(frozen=True, slots=True)
class GtinInfo:
    """The type, canonical digits and check digit of a GTIN, as `get_info` returns them."""

    type: str
    value: str
    check_digit: str


def _check_digit(data: str) -> int:
    """Return the check digit of the data digits: weights 3 and 1 from the right (R2, R3)."""
    total = sum(char_value(c) * (3 if (len(data) - i) % 2 else 1) for i, c in enumerate(data))
    return (10 - total % 10) % 10


def is_valid(value: str) -> bool:
    """Return whether `value` is 8, 12, 13 or 14 digits with the right check digit (gtin.R1 to R3).

    Never raises for the value.
    """
    s = canonical(value, _SHAPE)
    return s is not None and _check_digit(s[:-1]) == char_value(s[-1])


def get_info(value: str) -> GtinInfo:
    """Return the GTIN type, canonical digits and check digit of a valid GTIN.

    Raises invalid_input for a wrong length (R1), and invalid_check_digit for a wrong check
    digit (R3).
    """
    s = canonical_or_raise("gtin.getInfo", value, _SHAPE)
    if _check_digit(s[:-1]) != char_value(s[-1]):
        raise BrasilInterfaceError(
            ErrorKind.INVALID_CHECK_DIGIT,
            "gtin.getInfo",
            "gtin.getInfo: wrong check digit",
            rule="gtin.R3",
        )
    return GtinInfo(type=f"GTIN-{len(s)}", value=s, check_digit=s[-1])
