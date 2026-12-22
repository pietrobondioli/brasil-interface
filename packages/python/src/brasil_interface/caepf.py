# Copyright 2023-2026 Pietro Bondioli
"""CAEPF: Cadastro de Atividade Econômica da Pessoa Física, 14 digits (caepf.R1 to caepf.R8)."""

import re
from typing import Final

from brasil_interface._digits import DIGITS, mask, weighted_sum
from brasil_interface._normalise import MAX_CODE_POINTS, Shape, canonical, trim
from brasil_interface.errors import BrasilInterfaceError, ErrorKind

__all__ = [
    "format",
    "is_valid",
    "parse",
]

_SHAPE: Final = Shape(separators=" ./-", pattern=re.compile(r"[0-9]{14}"), rule="caepf.R1")
_MASK: Final = "ddd.ddd.ddd/ddd-dd"
_W1: Final = (6, 7, 8, 9, 2, 3, 4, 5, 6, 7, 8, 9)
_W2: Final = (5, 6, 7, 8, 9, 2, 3, 4, 5, 6, 7, 8, 9)


def _rule(value: object) -> str:
    """Return the rule a bad value breaks: R2 for a bad mark, else R1."""
    if isinstance(value, str) and len(value) <= MAX_CODE_POINTS:
        for c in trim(value):
            if c not in _SHAPE.separators and c not in DIGITS:
                return "caepf.R2"
    return "caepf.R1"


def _check_digit(digits: str, weights: tuple[int, ...]) -> int:
    """Return the weighted sum mod 11, with remainder 10 giving 0 (caepf.R4, R5)."""
    return (weighted_sum(digits, weights) % 11) % 10


def _check_ok(s: str) -> bool:
    """Return whether the last two digits are the two check digits (caepf.R4 to R6)."""
    dv1 = _check_digit(s[:12], _W1)
    dv2 = _check_digit(s[:12] + str(dv1), _W2)
    return s[12:] == f"{(dv1 * 10 + dv2 + 12) % 100:02d}"


def _canonical(fn: str, value: object) -> str:
    """Return the canonical CAEPF, or raise invalid_input naming the rule the value breaks."""
    s = canonical(value, _SHAPE)
    if s is None:
        msg = f"{fn}: value has the wrong shape"
        raise BrasilInterfaceError(ErrorKind.INVALID_INPUT, fn, msg, rule=_rule(value))
    return s


def is_valid(value: str) -> bool:
    """Return whether `value` has the shape and the check digits of a CAEPF (caepf.R4 to R6)."""
    s = canonical(value, _SHAPE)
    return s is not None and _check_ok(s)


def format(value: str) -> str:
    """Return the mask `ddd.ddd.ddd/ddd-dd` (caepf.R7)."""
    return mask(_MASK, _canonical("caepf.format", value))


def parse(value: str) -> str:
    """Return the 14-digit canonical form (caepf.R8)."""
    return _canonical("caepf.parse", value)
