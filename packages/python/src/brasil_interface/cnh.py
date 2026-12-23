# Copyright 2023-2026 Pietro Bondioli
"""CNH: national driving licence number (cnh.R1 to cnh.R11)."""

import re
from typing import Final

from brasil_interface._digits import (
    DIGITS,
    MODULUS,
    all_same,
    char_value,
    random_chars,
    weighted_sum,
)
from brasil_interface._normalise import Shape, Steps, canonical, canonical_or_raise

__all__ = [
    "generate",
    "is_valid",
    "parse",
]

_SHAPE: Final = Shape(
    separators=" ",
    pattern=re.compile(r"[0-9]{11}"),
    rule="cnh.R1",
    steps=Steps(
        symbol="cnh.R3",
        alphabet="cnh.R2",
        length="cnh.R1",
        chars=re.compile(r"[0-9]"),
    ),
)
_W_DV1: Final = (9, 8, 7, 6, 5, 4, 3, 2, 1)
_W_DV2: Final = (1, 2, 3, 4, 5, 6, 7, 8, 9)


def _check_digits(base: str) -> tuple[int, int]:
    """DV1, then DV2 from it with the `dsc` step (cnh.R4, cnh.R5)."""
    r1 = weighted_sum(base, _W_DV1) % MODULUS
    dv1 = 0 if r1 == MODULUS - 1 else r1
    dsc = 2 if r1 == MODULUS - 1 else 0
    x2 = (weighted_sum(base, _W_DV2) % MODULUS - dsc) % MODULUS
    return dv1, 0 if x2 >= MODULUS - 1 else x2


def _valid(s: str) -> bool:
    """Both check digits match (R4, R5) and the digits are not all the same (R6)."""
    dv1, dv2 = _check_digits(s[:9])
    return not all_same(s) and dv1 == char_value(s[9]) and dv2 == char_value(s[10])


def is_valid(value: str) -> bool:
    """Return whether `value` is a valid CNH."""
    s = canonical(value, _SHAPE)
    return s is not None and _valid(s)


def parse(value: str) -> str:
    """Return the 11-digit canonical form."""
    return canonical_or_raise("cnh.parse", value, _SHAPE)


def generate() -> str:
    """Return a random valid CNH. Test data only."""
    while True:
        base = random_chars(9, DIGITS)
        dv1, dv2 = _check_digits(base)
        s = f"{base}{dv1}{dv2}"
        if _valid(s):
            return s
