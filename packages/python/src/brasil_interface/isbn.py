# Copyright 2023-2026 Pietro Bondioli
"""ISBN-13: 13 digits with prefix 978 or 979 and a check digit (isbn.R1 to isbn.R5, R8)."""

import re
from dataclasses import dataclass
from typing import Final

from brasil_interface._digits import char_value
from brasil_interface._normalise import Shape, Steps, canonical, canonical_or_raise
from brasil_interface.errors import BrasilInterfaceError, ErrorKind

__all__ = [
    "IsbnInfo",
    "format",
    "get_info",
    "is_valid",
    "parse",
]

_SHAPE: Final = Shape(
    separators="- ",
    pattern=re.compile(r"[0-9]{13}"),
    rule="isbn.R1",
    steps=Steps(
        symbol="isbn.R2",
        alphabet="isbn.R2",
        length="isbn.R1",
        chars=re.compile(r"[0-9]"),
        size=13,
    ),
)
_PREFIXES: Final = ("978", "979")  # R3: the GS1 prefixes of the ISBN system


@dataclass(frozen=True, slots=True)
class IsbnInfo:
    """The canonical form, prefix and check digit of an ISBN-13, as `get_info` returns them."""

    canonical: str
    prefix: str
    check_digit: str


def _check_digit(s: str) -> int:
    """Return the check digit of the first 12 digits, weights 1 and 3 from the left (R4)."""
    total = sum(char_value(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(s[:12]))
    return (10 - total % 10) % 10


def is_valid(value: str) -> bool:
    """Return whether `value` is an ISBN-13 with prefix 978 or 979 and the right check digit.

    Never raises for the value.
    """
    s = canonical(value, _SHAPE)
    return s is not None and s.startswith(_PREFIXES) and _check_digit(s) == char_value(s[12])


def _checked(fn: str, value: str) -> str:
    """Return the 13 digits, or raise invalid_input for a bad shape (R1, R2) or prefix (R3)."""
    s = canonical_or_raise(fn, value, _SHAPE)
    if not s.startswith(_PREFIXES):
        raise BrasilInterfaceError(
            ErrorKind.INVALID_INPUT,
            fn,
            f"{fn}: prefix is not 978 or 979",
            rule="isbn.R3",
        )
    return s


def format(value: str) -> str:
    """Return the 13 digits with no hyphens. Checks the prefix (R3), not the check digit (C-SIG-2).

    Raises invalid_input if malformed.
    """
    return _checked("isbn.format", value)


def parse(value: str) -> str:
    """Return the 13-digit canonical form. Checks the prefix (R3), not the check digit (C-SIG-2).

    Raises invalid_input if malformed.
    """
    return _checked("isbn.parse", value)


def get_info(value: str) -> IsbnInfo:
    """Return the canonical form, prefix and check digit of a valid ISBN-13.

    Raises invalid_input for a wrong shape or a prefix other than 978 or 979 (R3), and
    invalid_check_digit for a wrong check digit (R4).
    """
    s = canonical_or_raise("isbn.getInfo", value, _SHAPE)
    if not s.startswith(_PREFIXES):
        raise BrasilInterfaceError(
            ErrorKind.INVALID_INPUT,
            "isbn.getInfo",
            "isbn.getInfo: prefix is not 978 or 979",
            rule="isbn.R3",
        )
    if _check_digit(s) != char_value(s[12]):
        raise BrasilInterfaceError(
            ErrorKind.INVALID_CHECK_DIGIT,
            "isbn.getInfo",
            "isbn.getInfo: wrong check digit",
            rule="isbn.R4",
        )
    return IsbnInfo(canonical=s, prefix=s[:3], check_digit=s[12])
