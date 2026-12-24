# Copyright 2023-2026 Pietro Bondioli
"""CPF: Receita Federal number of a natural person (cpf.R1 to cpf.R11)."""

import re
from dataclasses import dataclass
from typing import Final

from brasil_interface._data import CPF_REGIONS
from brasil_interface._digits import (
    DIGITS,
    all_same,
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
    "CpfInfo",
    "format",
    "generate",
    "get_info",
    "is_valid",
    "parse",
]


@dataclass(frozen=True, slots=True)
class CpfInfo:
    """Fiscal region of a valid CPF (cpf.R6)."""

    fiscal_region: str
    states: tuple[str, ...]


_SHAPE: Final = Shape(
    separators=" .-",
    pattern=re.compile(r"[0-9]{11}"),
    rule="cpf.R1",
    steps=Steps(
        symbol="cpf.R2",
        alphabet="cpf.R1",
        length="cpf.R1",
        chars=re.compile(r"[0-9]"),
    ),
)
_MASK: Final = "ddd.ddd.ddd-dd"
_W1: Final = (10, 9, 8, 7, 6, 5, 4, 3, 2)
_W2: Final = (11, 10, 9, 8, 7, 6, 5, 4, 3, 2)


def _wrong_digit_rule(s: str) -> str | None:
    """Return cpf.R3 or cpf.R4 for the wrong check digit, or None when both match."""
    if mod11(weighted_sum(s[:9], _W1)) != char_value(s[9]):
        return "cpf.R3"
    if mod11(weighted_sum(s[:10], _W2)) != char_value(s[10]):
        return "cpf.R4"
    return None


def _check_digits_ok(s: str) -> bool:
    return _wrong_digit_rule(s) is None


def _valid(s: str) -> bool:
    """Both check digits match (R3, R4) and the digits are not all the same (R5)."""
    return not all_same(s) and _check_digits_ok(s)


def _build() -> str:
    base = random_chars(9, DIGITS)
    dv1 = mod11(weighted_sum(base, _W1))
    return f"{base}{dv1}{mod11(weighted_sum(base + str(dv1), _W2))}"


def is_valid(value: str) -> bool:
    """Return whether `value` is a valid CPF."""
    s = canonical(value, _SHAPE)
    return s is not None and _valid(s)


def format(value: str, *, obfuscate: bool = False) -> str:
    """Return the mask `ddd.ddd.ddd-dd`, or `***.ddd.ddd-**` when `obfuscate` is true (cpf.R8)."""
    obfuscate = check_bool("cpf.format", "obfuscate", obfuscate)
    s = canonical_or_raise("cpf.format", value, _SHAPE)
    return mask(_MASK, f"***{s[3:9]}**" if obfuscate else s)


def parse(value: str) -> str:
    """Return the 11-digit canonical form."""
    return canonical_or_raise("cpf.parse", value, _SHAPE)


def generate(*, formatted: bool = False) -> str:
    """Return a random valid CPF. Test data only."""
    formatted = check_bool("cpf.generate", "formatted", formatted)
    s = _build()
    while not _valid(s):
        s = _build()
    return mask(_MASK, s) if formatted else s


def get_info(value: str) -> CpfInfo:
    """Return the fiscal region of a valid CPF (cpf.R6)."""
    s = canonical_or_raise("cpf.getInfo", value, _SHAPE)
    if all_same(s):
        raise BrasilInterfaceError(
            ErrorKind.INVALID_INPUT,
            "cpf.getInfo",
            "cpf.getInfo: all digits the same",
            rule="cpf.R5",
        )
    wrong = _wrong_digit_rule(s)
    if wrong is not None:
        raise BrasilInterfaceError(
            ErrorKind.INVALID_CHECK_DIGIT,
            "cpf.getInfo",
            "cpf.getInfo: check digits do not match",
            rule=wrong,
        )
    region = s[8]
    return CpfInfo(fiscal_region=region, states=tuple(CPF_REGIONS[region]))
