# Copyright 2023-2026 Pietro Bondioli
"""NF-e access key: 44 characters, 43 positions and a check digit (nfeKey.R1 to nfeKey.R9)."""

import re
from dataclasses import dataclass
from typing import Final

from brasil_interface._digits import key_check_digit, mask
from brasil_interface._normalise import Shape, Steps, canonical, canonical_or_raise
from brasil_interface.errors import BrasilInterfaceError, ErrorKind

__all__ = [
    "NfeKeyInfo",
    "format",
    "get_info",
    "is_valid",
    "parse",
]


@dataclass(frozen=True, slots=True)
class NfeKeyInfo:
    """The fields of a valid NF-e access key (nfeKey.R6, nfeKey.R7)."""

    uf: str
    year_month: str
    issuer: str
    model: str
    series: str
    number: str
    emission_type: str
    numeric_code: str
    check_digit: str


# Positions 7-18 may be upper-case letters (R4). Folding first makes a-z valid there (R3).
_SHAPE: Final = Shape(
    separators=" ",
    pattern=re.compile(r"[0-9]{6}[A-Z0-9]{12}[0-9]{26}"),
    rule="nfeKey.R4",
    upper=True,
    steps=Steps(
        symbol="nfeKey.R2",
        alphabet="nfeKey.R1",
        length="nfeKey.R1",
        chars=re.compile(r"[A-Z0-9]"),
        size=44,
    ),
)
_MASK: Final = "dddd dddd dddd dddd dddd dddd dddd dddd dddd dddd dddd"


def _check_ok(s: str) -> bool:
    """Return whether position 44 is the check digit of the first 43 (nfeKey.R5)."""
    return s[43] == key_check_digit(s[:43])


def is_valid(value: str) -> bool:
    """Return whether `value` is an NF-e access key: the shape and the check digit (R5)."""
    s = canonical(value, _SHAPE)
    return s is not None and _check_ok(s)


def format(value: str) -> str:
    """Return the 44 characters in groups of four, separated by spaces (nfeKey.R8)."""
    return mask(_MASK, canonical_or_raise("nfeKey.format", value, _SHAPE))


def parse(value: str) -> str:
    """Return the 44-character canonical form (nfeKey.R9)."""
    return canonical_or_raise("nfeKey.parse", value, _SHAPE)


def get_info(value: str) -> NfeKeyInfo:
    """Return the fields of a valid NF-e access key (nfeKey.R6, nfeKey.R7)."""
    s = canonical_or_raise("nfeKey.getInfo", value, _SHAPE)
    if not _check_ok(s):
        raise BrasilInterfaceError(
            ErrorKind.INVALID_CHECK_DIGIT,
            "nfeKey.getInfo",
            "nfeKey.getInfo: check digit does not match",
            rule="nfeKey.R5",
        )
    return NfeKeyInfo(
        uf=s[0:2],
        year_month=f"20{s[2:4]}-{s[4:6]}",
        issuer=s[6:20],
        model=s[20:22],
        series=s[22:25],
        number=s[25:34],
        emission_type=s[34],
        numeric_code=s[35:43],
        check_digit=s[43],
    )
