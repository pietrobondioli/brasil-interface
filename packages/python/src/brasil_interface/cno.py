# Copyright 2023-2026 Pietro Bondioli
"""CNO: Cadastro Nacional de Obras, 12 digits (cno.R1 to cno.R5)."""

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
    rule="cno.R1",
    steps=Steps(
        symbol="cno.R2",
        alphabet="cno.R2",
        length="cno.R1",
        chars=re.compile(r"[0-9]"),
    ),
)
_MASK: Final = "dd.ddd.ddddd/dd"
_W: Final = (7, 4, 1, 8, 5, 2, 1, 6, 3, 7, 4)


def _check_ok(s: str) -> bool:
    """Return whether position 12 is the check digit of the first 11 (cno.R3)."""
    total = weighted_sum(s[:11], _W)
    t = (total // 10) % 10 + total % 10
    return char_value(s[11]) == (10 - t % 10) % 10


def is_valid(value: str) -> bool:
    """Return whether `value` has the shape and the check digit of a CNO (cno.R3)."""
    s = canonical(value, _SHAPE)
    return s is not None and _check_ok(s)


def format(value: str) -> str:
    """Return the mask `dd.ddd.ddddd/dd` (cno.R4)."""
    return mask(_MASK, canonical_or_raise("cno.format", value, _SHAPE))


def parse(value: str) -> str:
    """Return the 12-digit canonical form (cno.R5)."""
    return canonical_or_raise("cno.parse", value, _SHAPE)
