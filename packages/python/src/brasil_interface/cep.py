# Copyright 2023-2026 Pietro Bondioli
"""CEP: Correios postal code, 8 digits (cep.R1 to cep.R8)."""

import re
from typing import Final

from brasil_interface._digits import DIGITS, mask, random_chars
from brasil_interface._normalise import MAX_CODE_POINTS, Shape, canonical, trim
from brasil_interface._options import check_bool
from brasil_interface.errors import BrasilInterfaceError, ErrorKind

__all__ = [
    "format",
    "generate",
    "is_valid",
]

_SHAPE: Final = Shape(separators=" .-", pattern=re.compile(r"[0-9]{8}"), rule="cep.R1")
_MASK: Final = "ddddd-ddd"


def _rule(value: object) -> str:
    """Return the rule a bad value breaks: R3 letter or digit, R2 mark, else R1."""
    if isinstance(value, str) and len(value) <= MAX_CODE_POINTS:
        for c in trim(value):
            if c not in _SHAPE.separators and c not in DIGITS:
                return "cep.R3" if c.isalnum() else "cep.R2"
    return _SHAPE.rule


def _canonical(fn: str, value: object) -> str:
    """Return the canonical CEP, or raise invalid_input naming the rule the value breaks."""
    s = canonical(value, _SHAPE)
    if s is None:
        msg = f"{fn}: value has the wrong shape"
        raise BrasilInterfaceError(ErrorKind.INVALID_INPUT, fn, msg, rule=_rule(value))
    return s


def is_valid(value: str) -> bool:
    """Return whether `value` has the shape of a CEP (cep.R4, cep.R5). No existence check."""
    return canonical(value, _SHAPE) is not None


def format(value: str) -> str:
    """Return the mask `00000-000` (cep.R6)."""
    return mask(_MASK, _canonical("cep.format", value))


def generate(*, formatted: bool = False) -> str:
    """Return a random 8-digit CEP (cep.R7). Test data only."""
    formatted = check_bool("cep.generate", "formatted", formatted)
    s = random_chars(8, DIGITS)
    return mask(_MASK, s) if formatted else s
