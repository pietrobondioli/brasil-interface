# Copyright 2023-2026 Pietro Bondioli
"""CEI: Cadastro Específico do INSS, 12 digits (cei.R1 to cei.R5)."""

import re
from typing import Final

from brasil_interface._digits import char_value, mask, weighted_sum
from brasil_interface._normalise import Shape, Steps, canonical, canonical_or_raise

__all__ = [
    "format",
    "is_valid",
    "parse",
]

_SHAPE: Final = Shape(
    separators=" ./-",
    pattern=re.compile(r"[0-9]{12}"),
    rule="cei.R1",
    steps=Steps(
        symbol="cei.R2",
        alphabet="cei.R2",
        length="cei.R1",
        chars=re.compile(r"[0-9]"),
    ),
)
_MASK: Final = "dd.ddd.ddddd/dd"
_W: Final = (7, 4, 1, 8, 5, 2, 1, 6, 3, 7, 4)


def _check_ok(s: str) -> bool:
    """Return whether position 12 is the check digit of the first 11 (cei.R3)."""
    total = weighted_sum(s[:11], _W)
    t = (total // 10) % 10 + total % 10
    return char_value(s[11]) == (10 - t % 10) % 10


def is_valid(value: str) -> bool:
    """Return whether `value` has the shape and the check digit of a CEI (cei.R3)."""
    s = canonical(value, _SHAPE)
    return s is not None and _check_ok(s)


def format(value: str) -> str:
    """Return the mask `dd.ddd.ddddd/dd` (cei.R4)."""
    return mask(_MASK, canonical_or_raise("cei.format", value, _SHAPE))


def parse(value: str) -> str:
    """Return the 12-digit canonical form (cei.R5)."""
    return canonical_or_raise("cei.parse", value, _SHAPE)
