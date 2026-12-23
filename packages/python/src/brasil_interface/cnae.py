# Copyright 2023-2026 Pietro Bondioli
"""CNAE: 7 digits, 1,332 subclasses of CNAE-Subclasses 2.3 (R1 to R6)."""

import re
import string
from dataclasses import dataclass
from typing import Final

from brasil_interface._data_cnae_cnae import CNAE_CNAE
from brasil_interface._digits import mask
from brasil_interface._normalise import MAX_CODE_POINTS, trim
from brasil_interface.errors import BrasilInterfaceError, ErrorKind

__all__ = ["CnaeInfo", "format", "get", "is_valid", "parse"]


@dataclass(frozen=True, slots=True)
class CnaeInfo:
    """The record of a subclass (cnae.R4): the seven-digit code and the description as served."""

    code: str
    description: str


_SEVEN: Final = re.compile(r"[0-9]{7}")
_PRINTED: Final = re.compile(r"([0-9]{4})-([0-9])/([0-9]{2})")  # the printed form NNNN-N/NN (R3)
_BY_CODE: Final = {row.code: row for row in CNAE_CNAE}
_SYMBOLS: Final = frozenset(string.punctuation) - {"-", "/"}


def _digits(value: object) -> str | None:
    """Return the seven digits of a value that satisfies R1 and R3, or None (C-NORM-2, -3, -8)."""
    if not isinstance(value, str) or len(value) > MAX_CODE_POINTS:
        return None
    s = trim(value).replace(" ", "")
    if _SEVEN.fullmatch(s):
        return s
    m = _PRINTED.fullmatch(s)
    return None if m is None else m[1] + m[2] + m[3]


def _rule(value: object) -> str:
    """Return the rule a wrong value breaks, in the order of R6: symbol, non-digit, then mask."""
    if not isinstance(value, str) or len(value) > MAX_CODE_POINTS:
        return "cnae.R1"
    s = trim(value).replace(" ", "")
    if any(c in _SYMBOLS for c in s):
        return "cnae.R3"
    if any(c not in "0123456789-/" for c in s):
        return "cnae.R1"
    return "cnae.R3" if "-" in s or "/" in s else "cnae.R1"


def _canonical(fn: str, value: object) -> str:
    """Return the seven digits, or raise invalid_input naming the rule the value breaks (R6)."""
    s = _digits(value)
    if s is None:
        msg = f"{fn}: value has the wrong shape"
        raise BrasilInterfaceError(ErrorKind.INVALID_INPUT, fn, msg, rule=_rule(value))
    return s


def is_valid(value: str) -> bool:
    """Return whether `value` is one of the 1,332 subclass codes of the list (R2)."""
    return get(value) is not None


def get(value: str) -> CnaeInfo | None:
    """Return the record of a subclass, or None if the code is not in the list (R4, C-NULL-1)."""
    s = _digits(value)
    row = None if s is None else _BY_CODE.get(s)
    if row is None:
        return None
    return CnaeInfo(row.code, row.description)


def format(value: str) -> str:
    """Return the code as `NNNN-N/NN` (R5)."""
    return mask("dddd-d/dd", _canonical("cnae.format", value))


def parse(value: str) -> str:
    """Return the seven digits, without checking the list (R3)."""
    return _canonical("cnae.parse", value)
