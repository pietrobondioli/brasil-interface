# Copyright 2023-2026 Pietro Bondioli
"""IBAN: Brazilian IBAN, 29 characters with BR and a check pair (iban.R1 to iban.R7)."""

import re
from dataclasses import dataclass
from itertools import accumulate
from typing import Final

from brasil_interface._digits import mask
from brasil_interface._normalise import Shape, canonical, folded
from brasil_interface.errors import BrasilInterfaceError, ErrorKind

__all__ = [
    "IbanInfo",
    "format",
    "get_info",
    "is_valid",
    "parse",
]

_SHAPE: Final = Shape(
    separators=" ",
    pattern=re.compile(r"BR[0-9]{25}[0-9A-Z]{2}"),
    rule="iban.R1",
    upper=True,
)
_LENGTH: Final = 29
_MASK: Final = "dddd dddd dddd dddd dddd dddd dddd d"
_PARTS: Final = (  # the characters of each part, in order, and the rule a wrong one breaks
    ("BR", "iban.R2"),
    ("[0-9]{2}", "iban.R3"),
    ("[0-9]{8}", "iban.R5"),
    ("[0-9]{5}", "iban.R6"),
    ("[0-9]{10}", "iban.R7"),
    ("[0-9A-Z]", "iban.R8"),
    ("[0-9A-Z]", "iban.R9"),
)
_PAIR_MIN: Final = 2  # R3: the check pair is 02 to 98
_PAIR_MAX: Final = 98


@dataclass(frozen=True, slots=True)
class IbanInfo:
    """The parts of a Brazilian IBAN, as `get_info` returns them."""

    ispb: str
    branch: str
    account: str
    account_type: str
    holder: str


def _check_pair(s: str) -> int:
    """Return the check digits as a number: positions 3 and 4 (R3)."""
    return int(s[2:4])


def _mod97(s: str) -> int:
    """Return the number mod 97 of `s` moved to the end, each letter as A=10 to Z=35 (R4)."""
    rotated = s[4:] + "BR" + s[2:4]
    digits = "".join(str(ord(c) - 55) if c.isalpha() else c for c in rotated)
    return int(digits) % 97


def _check_ok(s: str) -> bool:
    """Return whether the check pair is in 02 to 98 and the mod-97 check holds (R3, R4)."""
    return _PAIR_MIN <= _check_pair(s) <= _PAIR_MAX and _mod97(s) == 1


def _broken_rule(s: str | None) -> str:
    """Return the first rule a folded wrong value breaks: the length, then each part in order."""
    if s is None or len(s) != _LENGTH:
        return "iban.R1"
    shapes = accumulate(part for part, _ in _PARTS)
    rules = (rule for _, rule in _PARTS)
    return next(r for shape, r in zip(shapes, rules, strict=True) if re.match(shape, s) is None)


def _canonical(fn: str, value: object) -> str:
    """Return the canonical IBAN, or raise invalid_input naming the first rule the value breaks."""
    s = canonical(value, _SHAPE)
    if s is None:
        raise BrasilInterfaceError(
            ErrorKind.INVALID_INPUT,
            fn,
            f"{fn}: value has the wrong shape",
            rule=_broken_rule(folded(value, _SHAPE)),
        )
    return s


def is_valid(value: str) -> bool:
    """Return whether `value` is a Brazilian IBAN with the right check digits (iban.R1, R3, R4).

    Never raises for the value.
    """
    s = canonical(value, _SHAPE)
    return s is not None and _check_ok(s)


def format(value: str) -> str:
    """Return the canonical form in groups of four, separated by a space. Raises invalid_input."""
    return mask(_MASK, _canonical("iban.format", value))


def parse(value: str) -> str:
    """Return the 29-character canonical form. Raises invalid_input. No check digits."""
    return _canonical("iban.parse", value)


def get_info(value: str) -> IbanInfo:
    """Return the ISPB, branch, account, account type and holder of a valid IBAN.

    Raises invalid_input for a wrong shape, and invalid_check_digit for a wrong check pair:
    R3 when out of range, R4 otherwise.
    """
    s = _canonical("iban.getInfo", value)
    if not _check_ok(s):
        rule = "iban.R4" if _PAIR_MIN <= _check_pair(s) <= _PAIR_MAX else "iban.R3"
        raise BrasilInterfaceError(
            ErrorKind.INVALID_CHECK_DIGIT,
            "iban.getInfo",
            "iban.getInfo: wrong check digits",
            rule=rule,
        )
    return IbanInfo(
        ispb=s[4:12],
        branch=s[12:17],
        account=s[17:27],
        account_type=s[27:28],
        holder=s[28:],
    )
