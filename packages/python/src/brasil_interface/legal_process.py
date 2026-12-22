# Copyright 2023-2026 Pietro Bondioli
"""Legal process: CNJ number of a court case, with check digits (legalProcess.R1 to R9)."""

import re
from typing import Final

from brasil_interface._digits import DIGITS, mask, random_chars
from brasil_interface._normalise import Shape, canonical, canonical_or_raise
from brasil_interface._options import check_bool

__all__ = [
    "format",
    "generate",
    "is_valid",
]

# Separators are - . and space (C-NORM-3). `/` is not a separator.
_SHAPE: Final = Shape(separators="-. ", pattern=re.compile(r"[0-9]{20}"), rule="legalProcess.R1")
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
