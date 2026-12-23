# Copyright 2023-2026 Pietro Bondioli
"""Brazilian passport number: two letters and six digits, no check digit (passport.R1 to R7)."""

import re
import string
from typing import Final

from brasil_interface._digits import DIGITS, random_chars
from brasil_interface._normalise import Shape, bounded, canonical
from brasil_interface.errors import BrasilInterfaceError, ErrorKind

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
)
_SIX_DIGITS: Final = re.compile(r"[0-9]{6}")
_SIZE: Final = 8


def _canonical_or_raise(fn: str, value: str) -> str:
    """Return the canonical form, or raise invalid_input naming the first rule the value breaks."""
    s = canonical(value, _SHAPE)
    if s is None:
        # R1 (8 characters, six digits after two) is checked before R2 (two letters).
        folded = (bounded(value) or "").replace(" ", "")
        right_shape = len(folded) == _SIZE and _SIX_DIGITS.fullmatch(folded[2:]) is not None
        rule = "passport.R2" if right_shape else "passport.R1"
        message = f"{fn}: value has the wrong shape"
        raise BrasilInterfaceError(ErrorKind.INVALID_INPUT, fn, message, rule=rule)
    return s


def is_valid(value: str) -> bool:
    """Return whether `value` is two letters and six digits, after trim, spaces and case (R6)."""
    return canonical(value, _SHAPE) is not None


def format(value: str) -> str:
    """Return the canonical 8-character form, upper case, with no spaces (passport.R5)."""
    return _canonical_or_raise("passport.format", value)


def parse(value: str) -> str:
    """Return the canonical 8-character form of a passport number (passport.R5)."""
    return _canonical_or_raise("passport.parse", value)


def generate() -> str:
    """Return a random passport number: two letters A to Z and six digits. Test data only."""
    return random_chars(2, string.ascii_uppercase) + random_chars(6, DIGITS)
