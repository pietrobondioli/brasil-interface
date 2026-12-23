# Copyright 2023-2026 Pietro Bondioli
"""classTrib, the cClassTrib code: 6 digits, 173 codes on the SVRS page (classTrib.R1 to R3)."""

import re
from dataclasses import dataclass
from typing import Final

from brasil_interface._data_class_trib_class_trib import CLASS_TRIB_CLASS_TRIB
from brasil_interface._normalise import Shape, canonical

__all__ = ["ClassTribInfo", "get", "is_valid"]


@dataclass(frozen=True, slots=True)
class ClassTribInfo:
    """A cClassTrib record (classTrib.R3): code, description, CST and validity (DEC-245)."""

    code: str
    description: str
    cst: str
    valid_from: str
    valid_until: str | None


# C-NORM-3: the ASCII space is the only separator. Any other character is invalid (R1).
_SHAPE: Final = Shape(separators=" ", pattern=re.compile(r"[0-9]{6}"), rule="classTrib.R1")
_BY_CODE: Final = {row.code: row for row in CLASS_TRIB_CLASS_TRIB}


def is_valid(value: str) -> bool:
    """Return whether `value` is one of the 173 codes of the table, after R1 (R2)."""
    return get(value) is not None


def get(value: str) -> ClassTribInfo | None:
    """Return the record of a code, or None if it is not one of the 173 codes (R3, C-NULL-1)."""
    s = canonical(value, _SHAPE)
    row = None if s is None else _BY_CODE.get(s)
    if row is None:
        return None
    return ClassTribInfo(row.code, row.description, row.cst, row.valid_from, row.valid_until)
