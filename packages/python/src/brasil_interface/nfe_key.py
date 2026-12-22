# Copyright 2023-2026 Pietro Bondioli
"""NF-e access key: 44 characters, 43 positions and a check digit (nfeKey.R1 to nfeKey.R9)."""

import re
from dataclasses import dataclass
from typing import Final

from brasil_interface._digits import key_check_digit, mask
from brasil_interface._normalise import MAX_CODE_POINTS, Shape, canonical, trim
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
)
_SIZE: Final = 44
_MASK: Final = "dddd dddd dddd dddd dddd dddd dddd dddd dddd dddd dddd"


def _rule(value: object) -> str:
    """Return the rule a bad value breaks: R1 for the length, R2 for a symbol, else R4."""
    if not isinstance(value, str) or len(value) > MAX_CODE_POINTS:
        return "nfeKey.R1"
    bare = "".join(c for c in trim(value) if c not in _SHAPE.separators)
    if not all(c.isalnum() for c in bare):
        return "nfeKey.R2"
    if not all(c.isascii() for c in bare):
        return "nfeKey.R4"
    return "nfeKey.R4" if len(bare) == _SIZE else "nfeKey.R1"


def _check_ok(s: str) -> bool:
    """Return whether position 44 is the check digit of the first 43 (nfeKey.R5)."""
    return s[43] == key_check_digit(s[:43])


def _canonical(fn: str, value: object) -> str:
    """Return the canonical key, or raise invalid_input naming the rule the value breaks."""
    s = canonical(value, _SHAPE)
    if s is None:
        msg = f"{fn}: value has the wrong shape"
        raise BrasilInterfaceError(ErrorKind.INVALID_INPUT, fn, msg, rule=_rule(value))
    return s


def is_valid(value: str) -> bool:
    """Return whether `value` is an NF-e access key: the shape and the check digit (R5)."""
    s = canonical(value, _SHAPE)
    return s is not None and _check_ok(s)


def format(value: str) -> str:
    """Return the 44 characters in groups of four, separated by spaces (nfeKey.R8)."""
    return mask(_MASK, _canonical("nfeKey.format", value))


def parse(value: str) -> str:
    """Return the 44-character canonical form (nfeKey.R9)."""
    return _canonical("nfeKey.parse", value)


def get_info(value: str) -> NfeKeyInfo:
    """Return the fields of a valid NF-e access key (nfeKey.R6, nfeKey.R7)."""
    s = _canonical("nfeKey.getInfo", value)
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
