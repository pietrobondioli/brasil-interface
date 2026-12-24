# Copyright 2023-2026 Pietro Bondioli
"""Legal process: CNJ number of a court case, with check digits (legalProcess.R1 to R9)."""

import re
from dataclasses import dataclass
from typing import Final

from brasil_interface._digits import DIGITS, mask, random_chars
from brasil_interface._normalise import Shape, Steps, canonical, canonical_or_raise
from brasil_interface._options import check_bool
from brasil_interface.errors import BrasilInterfaceError, ErrorKind

__all__ = [
    "LegalProcessInfo",
    "format",
    "generate",
    "get_info",
    "is_valid",
    "parse",
]


@dataclass(frozen=True, slots=True)
class LegalProcessInfo:
    """The parts of a valid process number, all text with leading zeros kept (legalProcess.R11)."""

    sequence: str
    check_digits: str
    year: str
    branch: str
    court: str
    unit: str


# Separators are - . and space (C-NORM-3). `/` is not a separator.
_SHAPE: Final = Shape(
    separators="-. ",
    pattern=re.compile(r"[0-9]{20}"),
    rule="legalProcess.R1",
    steps=Steps(
        symbol="legalProcess.R2",
        alphabet="legalProcess.R1",
        length="legalProcess.R1",
        chars=re.compile(r"[0-9]"),
    ),
)
_MASK: Final = "ddddddd-dd.dddd.d.dd.dddd"


def _valid(s: str) -> bool:
    """NNNNNNN AAAA J TR OOOO DD read as one number has remainder 1 mod 97 (R4)."""
    return int(s[:7] + s[9:] + s[7:9]) % 97 == 1


def is_valid(value: str) -> bool:
    """Return whether `value` is a process number with correct check digits (R1 to R6)."""
    s = canonical(value, _SHAPE)
    return s is not None and _valid(s)


def format(value: str) -> str:
    """Return the mask `NNNNNNN-DD.AAAA.J.TR.OOOO`. The check digits are not checked (R8)."""
    return mask(_MASK, canonical_or_raise("legalProcess.format", value, _SHAPE))


def generate(*, formatted: bool = False) -> str:
    """Return a random process number with correct check digits (R3, R4). Test data only."""
    formatted = check_bool("legalProcess.generate", "formatted", formatted)
    base = random_chars(18, DIGITS)
    dd = f"{98 - int(base + '00') % 97:02d}"
    s = f"{base[:7]}{dd}{base[7:]}"
    return mask(_MASK, s) if formatted else s


def parse(value: str) -> str:
    """Return the 20-digit canonical form. Checks the shape only, not the check digits (R10)."""
    return canonical_or_raise("legalProcess.parse", value, _SHAPE)


def get_info(value: str) -> LegalProcessInfo:
    """Return the parts of a valid number (R11). Raises invalid_check_digit when R4 fails (R12)."""
    s = canonical_or_raise("legalProcess.getInfo", value, _SHAPE)
    if not _valid(s):
        raise BrasilInterfaceError(
            ErrorKind.INVALID_CHECK_DIGIT,
            "legalProcess.getInfo",
            "legalProcess.getInfo: check digits do not match",
            rule="legalProcess.R4",
        )
    return LegalProcessInfo(
        sequence=s[:7],
        check_digits=s[7:9],
        year=s[9:13],
        branch=s[13:14],
        court=s[14:16],
        unit=s[16:20],
    )
