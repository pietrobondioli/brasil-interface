# Copyright 2023-2026 Pietro Bondioli
"""CNPJ: company number, numeric or alphanumeric (cnpj.R1 to cnpj.R14)."""

import re
from typing import Final

from brasil_interface._digits import (
    ALNUM_UPPER,
    char_value,
    mask,
    mod11,
    random_chars,
    weighted_sum,
)
from brasil_interface._normalise import Shape, canonical, canonical_or_raise
from brasil_interface._options import check_bool

__all__ = [
    "format",
    "generate",
    "is_valid",
    "parse",
]

_SHAPE: Final = Shape(
    separators=" ./-",
    pattern=re.compile(r"[0-9A-Z]{12}[0-9]{2}"),
    rule="cnpj.R1",
    upper=True,
)
_MASK: Final = "dd.ddd.ddd/dddd-dd"
_W1: Final = (5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)
_W2: Final = (6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)


def _check_digits_ok(s: str) -> bool:
    dv1 = mod11(weighted_sum(s[:12], _W1))
    dv2 = mod11(weighted_sum(s[:13], _W2))
    return dv1 == char_value(s[12]) and dv2 == char_value(s[13])


def is_valid(value: str) -> bool:
    """Return whether `value` is a valid CNPJ."""
    s = canonical(value, _SHAPE)
    return s is not None and _check_digits_ok(s)


def format(value: str) -> str:
    """Return the mask `dd.ddd.ddd/dddd-dd`."""
    return mask(_MASK, canonical_or_raise("cnpj.format", value, _SHAPE))


def parse(value: str) -> str:
    """Return the 14-character canonical form."""
    return canonical_or_raise("cnpj.parse", value, _SHAPE)


def generate(*, formatted: bool = False) -> str:
    """Return a random valid CNPJ. Test data only."""
    formatted = check_bool("cnpj.generate", "formatted", formatted)
    base = random_chars(12, ALNUM_UPPER)
    dv1 = mod11(weighted_sum(base, _W1))
    s = f"{base}{dv1}{mod11(weighted_sum(base + str(dv1), _W2))}"
    return mask(_MASK, s) if formatted else s
