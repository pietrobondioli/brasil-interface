# Copyright 2023-2026 Pietro Bondioli
"""CNS: Cartão Nacional de Saúde, 15 digits (cns.R1 to cns.R7)."""

import re
from typing import Final

from brasil_interface._digits import char_value
from brasil_interface._normalise import Shape, Steps, canonical, canonical_or_raise

__all__ = [
    "format",
    "is_valid",
    "parse",
]

_SHAPE: Final = Shape(
    separators=" ",
    pattern=re.compile(r"[0-9]{15}"),
    rule="cns.R1",
    steps=Steps(
        symbol="cns.R2",
        alphabet="cns.R2",
        length="cns.R1",
        chars=re.compile(r"[0-9]"),
        size=15,
    ),
)


def _weighted(s: str, n: int) -> int:
    """Return the weighted sum of the first `n` digits, weights 15 down to 1 at most (R4, R7)."""
    return sum(char_value(s[p - 1]) * (16 - p) for p in range(1, n + 1))


def _definitive_ok(s: str) -> bool:
    """Return whether a definitive number (first digit 1 or 2) has the right check (R4 to R6)."""
    total = _weighted(s, 11)
    r = total % 11
    if r == 1:
        return s[11:14] == "001" and s[14] == str(11 - (total + 2) % 11)
    dv = 0 if r == 0 else 11 - r
    return s[11:14] == "000" and s[14] == str(dv)


def _checks_ok(s: str) -> bool:
    """Return whether the check of R3 to R7 holds: the first digit names the type (DEC-104)."""
    if s[0] in "12":
        return _definitive_ok(s)
    if s[0] in "789":
        return _weighted(s, 15) % 11 == 0
    return False


def is_valid(value: str) -> bool:
    """Return whether `value` is a CNS with the right shape and check digits (cns.R1 to R7).

    Never raises for the value.
    """
    s = canonical(value, _SHAPE)
    return s is not None and _checks_ok(s)


def format(value: str) -> str:
    """Return the 15 canonical digits, with no mask (DEC-105). Raises invalid_input if malformed."""
    return canonical_or_raise("cns.format", value, _SHAPE)


def parse(value: str) -> str:
    """Return the 15-digit canonical form. Raises invalid_input if malformed. No check digits."""
    return canonical_or_raise("cns.parse", value, _SHAPE)
