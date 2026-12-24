# Copyright 2023-2026 Pietro Bondioli
"""CNPJ: company number, numeric or alphanumeric (cnpj.R1 to cnpj.R13)."""

import re
from dataclasses import dataclass
from typing import Final

from brasil_interface._digits import (
    ALNUM_UPPER,
    char_value,
    mask,
    mod11,
    random_chars,
    weighted_sum,
)
from brasil_interface._normalise import Shape, Steps, canonical, canonical_or_raise
from brasil_interface._options import check_bool
from brasil_interface.errors import BrasilInterfaceError, ErrorKind

__all__ = [
    "CnpjInfo",
    "format",
    "generate",
    "get_info",
    "is_valid",
    "parse",
]


@dataclass(frozen=True, slots=True)
class CnpjInfo:
    """Root, branch and check digits of a valid CNPJ (cnpj.R12)."""

    root: str
    branch: str
    check_digits: str


_SHAPE: Final = Shape(
    separators=" ./-",
    pattern=re.compile(r"[0-9A-Z]{12}[0-9]{2}"),
    rule="cnpj.R1",
    upper=True,
    steps=Steps(
        symbol="cnpj.R2",
        alphabet="cnpj.R1",
        length="cnpj.R1",
        chars=re.compile(r"[A-Z0-9]"),
    ),
)
_MASK: Final = "dd.ddd.ddd/dddd-dd"
_W1: Final = (5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)
_W2: Final = (6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)


def _wrong_digit_rule(s: str) -> str | None:
    """Return cnpj.R5 or cnpj.R6 for the first wrong check digit, or None when both match."""
    if mod11(weighted_sum(s[:12], _W1)) != char_value(s[12]):
        return "cnpj.R5"
    if mod11(weighted_sum(s[:13], _W2)) != char_value(s[13]):
        return "cnpj.R6"
    return None


def is_valid(value: str) -> bool:
    """Return whether `value` is a valid CNPJ."""
    s = canonical(value, _SHAPE)
    return s is not None and _wrong_digit_rule(s) is None


def format(value: str) -> str:
    """Return the mask `dd.ddd.ddd/dddd-dd`."""
    return mask(_MASK, canonical_or_raise("cnpj.format", value, _SHAPE))


def parse(value: str) -> str:
    """Return the 14-character canonical form."""
    return canonical_or_raise("cnpj.parse", value, _SHAPE)


def get_info(value: str) -> CnpjInfo:
    """Return the root, branch and check digits of a valid CNPJ (cnpj.R12)."""
    s = canonical_or_raise("cnpj.getInfo", value, _SHAPE)
    rule = _wrong_digit_rule(s)
    if rule is not None:
        raise BrasilInterfaceError(
            ErrorKind.INVALID_CHECK_DIGIT,
            "cnpj.getInfo",
            "cnpj.getInfo: check digits do not match",
            rule=rule,
        )
    return CnpjInfo(root=s[:8], branch=s[8:12], check_digits=s[12:])


def generate(*, formatted: bool = False) -> str:
    """Return a random valid CNPJ. Test data only."""
    formatted = check_bool("cnpj.generate", "formatted", formatted)
    base = random_chars(12, ALNUM_UPPER)
    dv1 = mod11(weighted_sum(base, _W1))
    s = f"{base}{dv1}{mod11(weighted_sum(base + str(dv1), _W2))}"
    return mask(_MASK, s) if formatted else s
