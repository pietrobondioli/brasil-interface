# Copyright 2023-2026 Pietro Bondioli
"""Brazilian passport number: two letters and six digits, no check digit (passport.R1 to R7)."""

import re
import string
from typing import Final

from brasil_interface._digits import DIGITS, random_chars
from brasil_interface._normalise import Shape, Steps, canonical, canonical_or_raise

__all__ = [
    "format",
    "generate",
    "is_valid",
    "parse",
]

_SHAPE: Final = Shape(
    separators=" ",
    pattern=re.compile(r"[A-Z]{2}[0-9]{6}"),
    rule="passport.R1",
    upper=True,
    steps=Steps(
        symbol="passport.R1",
        alphabet="passport.R2",
        length="passport.R1",
        chars=re.compile(r"[A-Z0-9]"),
        size=8,
    ),
)


def is_valid(value: str) -> bool:
    """Return whether `value` is two letters and six digits, after trim, spaces and case (R6)."""
    return canonical(value, _SHAPE) is not None


def format(value: str) -> str:
    """Return the canonical 8-character form, upper case, with no spaces (passport.R5)."""
    return canonical_or_raise("passport.format", value, _SHAPE)


def parse(value: str) -> str:
    """Return the canonical 8-character form of a passport number (passport.R5)."""
    return canonical_or_raise("passport.parse", value, _SHAPE)


def generate() -> str:
    """Return a random passport number: two letters A to Z and six digits. Test data only."""
    return random_chars(2, string.ascii_uppercase) + random_chars(6, DIGITS)
