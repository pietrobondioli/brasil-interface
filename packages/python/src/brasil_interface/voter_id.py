# Copyright 2023-2026 Pietro Bondioli
"""Voter ID (titulo de eleitor): 12 digits with UF code and two check digits (voterId.R1 to R14)."""

import re
import secrets
from dataclasses import dataclass
from typing import Final

from brasil_interface._data import VOTER_ID_UF_CODES
from brasil_interface._digits import DIGITS, MODULUS, char_value, random_chars, weighted_sum
from brasil_interface._normalise import Shape, Steps, canonical, canonical_or_raise
from brasil_interface._options import Mode, check_mode
from brasil_interface.errors import BrasilInterfaceError, ErrorKind

__all__ = [
    "VoterIdInfo",
    "generate",
    "get_info",
    "is_valid",
    "parse",
]


@dataclass(frozen=True, slots=True)
class VoterIdInfo:
    """UF of issue of a valid voter ID (voterId.R10)."""

    uf: str


_SHAPE: Final = Shape(
    separators=" ",
    pattern=re.compile(r"[0-9]{12}"),
    rule="voterId.R1",
    steps=Steps(
        symbol="voterId.R2",
        alphabet="voterId.R2",
        length="voterId.R1",
        chars=re.compile(r"[0-9]"),
    ),
)
_W1: Final = (2, 3, 4, 5, 6, 7, 8, 9)
_W2: Final = (7, 8, 9)


def _uf_code(s: str) -> int:
    """Return the UF code at positions 9-10."""
    return int(s[8:10])


def _uf_ok(s: str) -> bool:
    """UF code is 01-28 (R4)."""
    return 1 <= _uf_code(s) <= len(VOTER_ID_UF_CODES)


def _accepted(total: int, uf: int, mode: Mode) -> tuple[int, ...]:
    """Return the digits accepted for the remainder of `total` (R7)."""
    r = total % 11
    if r == MODULUS - 1:
        return (0,)
    if r == 0 and uf in (1, 2):
        return (1,) if mode == "strict" else (0, 1)
    return (r,)


def _wrong_digit_rule(s: str, mode: Mode) -> str | None:
    """Return the rule of the first check digit wrong in `mode` (R5, R6). DV2 reads DV1 as is."""
    uf = _uf_code(s)
    if char_value(s[10]) not in _accepted(weighted_sum(s[:8], _W1), uf, mode):
        return "voterId.R5"
    if char_value(s[11]) not in _accepted(weighted_sum(s[8:11], _W2), uf, mode):
        return "voterId.R6"
    return None


def is_valid(value: str, *, mode: Mode = "permissive") -> bool:
    """Return whether `value` is a valid voter ID. `strict` removes the SP/MG remainder-0 case."""
    checked = check_mode("voterId.isValid", mode)
    s = canonical(value, _SHAPE)
    return s is not None and _uf_ok(s) and _wrong_digit_rule(s, checked) is None


def parse(value: str) -> str:
    """Return the 12-digit canonical form."""
    return canonical_or_raise("voterId.parse", value, _SHAPE)


def generate() -> str:
    """Return a random valid voter ID in strict mode, UF 01-28. Test data only."""
    uf = secrets.randbelow(len(VOTER_ID_UF_CODES)) + 1
    head = random_chars(8, DIGITS) + f"{uf:02d}"
    dv1 = _accepted(weighted_sum(head[:8], _W1), uf, "strict")[0]
    dv2 = _accepted(weighted_sum(head[8:] + str(dv1), _W2), uf, "strict")[0]
    return f"{head}{dv1}{dv2}"


def get_info(value: str) -> VoterIdInfo:
    """Return the UF of issue of a valid voter ID, permissive mode (voterId.R10, R11)."""
    s = canonical_or_raise("voterId.getInfo", value, _SHAPE)
    if not _uf_ok(s):
        raise BrasilInterfaceError(
            ErrorKind.INVALID_INPUT,
            "voterId.getInfo",
            "voterId.getInfo: UF code outside 01-28",
            rule="voterId.R4",
        )
    rule = _wrong_digit_rule(s, "permissive")
    if rule is not None:
        raise BrasilInterfaceError(
            ErrorKind.INVALID_CHECK_DIGIT,
            "voterId.getInfo",
            "voterId.getInfo: check digits do not match",
            rule=rule,
        )
    return VoterIdInfo(uf=VOTER_ID_UF_CODES[s[8:10]])
