# Copyright 2023-2026 Pietro Bondioli
"""CEI: Cadastro Específico do INSS, 12 digits (cei.R1 to cei.R5)."""

import re
from typing import Final

from brasil_interface._digits import DIGITS, char_value, mask, weighted_sum
from brasil_interface._normalise import MAX_CODE_POINTS, Shape, canonical, trim
from brasil_interface.errors import BrasilInterfaceError, ErrorKind

__all__ = [
    "format",
    "is_valid",
    "parse",
]

_SHAPE: Final = Shape(separators=" ./-", pattern=re.compile(r"[0-9]{12}"), rule="cei.R1")
_MASK: Final = "dd.ddd.ddddd/dd"
_W: Final = (7, 4, 1, 8, 5, 2, 1, 6, 3, 7, 4)


def _rule(value: object) -> str:
    """Return the rule a bad value breaks: R2 for a bad mark, else R1."""
    if isinstance(value, str) and len(value) <= MAX_CODE_POINTS:
        for c in trim(value):
            if c not in _SHAPE.separators and c not in DIGITS:
                return "cei.R2"
    return "cei.R1"


def _check_ok(s: str) -> bool:
    """Return whether position 12 is the check digit of the first 11 (cei.R3)."""
    total = weighted_sum(s[:11], _W)
    t = (total // 10) % 10 + total % 10
    return char_value(s[11]) == (10 - t % 10) % 10


def _canonical(fn: str, value: object) -> str:
    """Return the canonical CEI, or raise invalid_input naming the rule the value breaks."""
    s = canonical(value, _SHAPE)
    if s is None:
        msg = f"{fn}: value has the wrong shape"
        raise BrasilInterfaceError(ErrorKind.INVALID_INPUT, fn, msg, rule=_rule(value))
    return s


def is_valid(value: str) -> bool:
    """Return whether `value` has the shape and the check digit of a CEI (cei.R3)."""
    s = canonical(value, _SHAPE)
    return s is not None and _check_ok(s)


def format(value: str) -> str:
    """Return the mask `dd.ddd.ddddd/dd` (cei.R4)."""
    return mask(_MASK, _canonical("cei.format", value))


def parse(value: str) -> str:
    """Return the 12-digit canonical form (cei.R5)."""
    return _canonical("cei.parse", value)
