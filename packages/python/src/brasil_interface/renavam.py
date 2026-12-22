# Copyright 2023-2026 Pietro Bondioli
"""RENAVAM: national vehicle registry number (renavam.R1 to renavam.R8)."""

import re
from typing import Final

from brasil_interface._digits import DIGITS, MODULUS, char_value, random_chars, weighted_sum
from brasil_interface._normalise import Shape, canonical

__all__ = [
    "generate",
    "is_valid",
]

_SHAPE: Final = Shape(
    separators=" ",
    pattern=re.compile(r"[0-9]{9}(?:[0-9]{2})?"),
    rule="renavam.R1",
)
_W: Final = (3, 2, 9, 8, 7, 6, 5, 4, 3, 2)
_FULL_LENGTH: Final = 11


def _check_digit(base: str) -> int:
    """Return (sum times 10) mod 11, with remainder 10 giving 0 (R6)."""
    r = (weighted_sum(base, _W) * 10) % MODULUS
    return 0 if r == MODULUS - 1 else r


def _padded(value: object) -> str | None:
    """Return the canonical 11 digits. A 9-digit historical code gets `00` on the left (R3)."""
    s = canonical(value, _SHAPE)
    if s is None or len(s) == _FULL_LENGTH:
        return s
    return f"00{s}"


def is_valid(value: str) -> bool:
    """Return whether `value` is a valid RENAVAM."""
    s = _padded(value)
    return s is not None and _check_digit(s[:10]) == char_value(s[10])


def generate() -> str:
    """Return a random valid RENAVAM. Test data only."""
    base = random_chars(10, DIGITS)
    return f"{base}{_check_digit(base)}"
