# Copyright 2023-2026 Pietro Bondioli
"""SUFRAMA registration, 9 digits with a check digit (suframa.R1 to suframa.R8)."""

import re
import secrets
from typing import Final

from brasil_interface._digits import DIGITS, mod11, random_chars, weighted_sum
from brasil_interface._normalise import Shape, Steps, canonical, canonical_or_raise
from brasil_interface.errors import BrasilInterfaceError, ErrorKind

__all__ = [
    "format",
    "generate",
    "is_valid",
    "parse",
]

_SHAPE: Final = Shape(
    separators="",
    pattern=re.compile(r"[0-9]{8,9}"),
    rule="suframa.R1",
    steps=Steps(
        symbol="suframa.R2",
        alphabet="suframa.R1",
        length="suframa.R1",
        chars=re.compile(r"[0-9]"),
        size=9,
    ),
)
_W: Final = (9, 8, 7, 6, 5, 4, 3, 2)


def _nine(digits: str) -> str:
    """Return the 9-digit form: an 8-digit value gets one `0` on the left (suframa.R3)."""
    return digits.rjust(9, "0")


def _check_digit(body: str) -> str:
    """Return the check digit of the first 8 digits (suframa.R5)."""
    return str(mod11(weighted_sum(body, _W)))


def is_valid(value: str) -> bool:
    """Return whether `value` is a SUFRAMA registration (suframa.R4, suframa.R5, suframa.R6)."""
    s = canonical(value, _SHAPE)
    if s is None:
        return False
    v = _nine(s)
    return not v.startswith("00") and v[8] == _check_digit(v[:8])


def _shaped(fn: str, value: str) -> str:
    """Return the 9-digit form; a `00` prefix raises invalid_input naming suframa.R4 (C-SIG-2)."""
    v = _nine(canonical_or_raise(fn, value, _SHAPE))
    if v.startswith("00"):
        raise BrasilInterfaceError(
            ErrorKind.INVALID_INPUT,
            fn,
            f"{fn}: value starts with 00",
            rule="suframa.R4",
        )
    return v


def format(value: str) -> str:
    """Return the 9-digit canonical form (suframa.R3, suframa.R4, suframa.R7)."""
    return _shaped("suframa.format", value)


def parse(value: str) -> str:
    """Return the 9-digit canonical form (suframa.R3, suframa.R4, suframa.R7)."""
    return _shaped("suframa.parse", value)


def generate() -> str:
    """Return a random value that passes `is_valid` (suframa.R8). Test data only."""
    body = f"{secrets.randbelow(99) + 1:02d}" + random_chars(6, DIGITS)
    return body + _check_digit(body)
