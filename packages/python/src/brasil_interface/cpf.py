# Copyright 2023-2026 Pietro Bondioli
"""CPF: Receita Federal number of a natural person (cpf.R1 to cpf.R11)."""

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Final

from brasil_interface._digits import (
    DIGITS,
    all_same,
    char_value,
    mask,
    mod11,
    random_chars,
    weighted_sum,
)
from brasil_interface._normalise import Shape, canonical, canonical_or_raise
from brasil_interface.errors import BrasilInterfaceError, ErrorKind


@dataclass(frozen=True, slots=True)
class CpfInfo:
    """Fiscal region of a valid CPF (cpf.R6)."""

    fiscal_region: str
    states: tuple[str, ...]


SHAPE: Final = Shape(separators=" .-", pattern=re.compile(r"[0-9]{11}"))
MASK: Final = "ddd.ddd.ddd-dd"
W1: Final = (10, 9, 8, 7, 6, 5, 4, 3, 2)
W2: Final = (11, 10, 9, 8, 7, 6, 5, 4, 3, 2)

# Fiscal region (position 9) to UFs, cpf.R6. Regions 5-8 are unconfirmed in the source (DEC-20).
REGIONS: Final[Mapping[str, tuple[str, ...]]] = {
    "0": ("RS",),
    "1": ("DF", "GO", "MS", "MT", "TO"),
    "2": ("AC", "AM", "AP", "PA", "RO", "RR"),
    "3": ("CE", "MA", "PI"),
    "4": ("AL", "PB", "PE", "RN"),
    "5": ("BA", "SE"),
    "6": ("MG",),
    "7": ("ES", "RJ"),
    "8": ("SP",),
    "9": ("PR", "SC"),
}


def _check_digits_ok(s: str) -> bool:
    dv1 = mod11(weighted_sum(s[:9], W1))
    dv2 = mod11(weighted_sum(s[:10], W2))
    return dv1 == char_value(s[9]) and dv2 == char_value(s[10])


def _valid(s: str) -> bool:
    """Both check digits match (R3, R4) and the digits are not all the same (R5)."""
    return not all_same(s) and _check_digits_ok(s)


def _build() -> str:
    base = random_chars(9, DIGITS)
    dv1 = mod11(weighted_sum(base, W1))
    return f"{base}{dv1}{mod11(weighted_sum(base + str(dv1), W2))}"


def is_valid(value: str) -> bool:
    """Return whether `value` is a valid CPF."""
    s = canonical(value, SHAPE)
    return s is not None and _valid(s)


def format(value: str, *, obfuscate: bool = False) -> str:  # noqa: A001
    """Return the mask `ddd.ddd.ddd-dd`, or `***.ddd.ddd-**` when `obfuscate` is true (cpf.R8)."""
    s = canonical_or_raise("cpf.format", value, SHAPE)
    return mask(MASK, f"***{s[3:9]}**" if obfuscate else s)


def parse(value: str) -> str:
    """Return the 11-digit canonical form."""
    return canonical_or_raise("cpf.parse", value, SHAPE)


def generate(*, formatted: bool = False) -> str:
    """Return a random valid CPF. Test data only."""
    s = _build()
    while not _valid(s):
        s = _build()
    return mask(MASK, s) if formatted else s


def get_info(value: str) -> CpfInfo:
    """Return the fiscal region of a valid CPF."""
    s = canonical_or_raise("cpf.getInfo", value, SHAPE)
    if not _valid(s):
        raise BrasilInterfaceError(
            ErrorKind.INVALID_CHECK_DIGIT,
            "cpf.getInfo",
            "cpf.getInfo: check digits do not match",
        )
    region = s[8]
    return CpfInfo(fiscal_region=region, states=REGIONS.get(region, ()))
