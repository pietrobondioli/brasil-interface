# Copyright 2023-2026 Pietro Bondioli
"""CST IBS/CBS, the tax situation code: 3 digits, 18 codes on the SVRS page (cstIbsCbs.R1 to R3)."""

import re
from dataclasses import dataclass
from typing import Final

from brasil_interface._data_cst_ibs_cbs_cst_ibs_cbs import CST_IBS_CBS_CST_IBS_CBS
from brasil_interface._normalise import Shape, canonical

__all__ = ["CstIbsCbsInfo", "get", "is_valid"]


@dataclass(frozen=True, slots=True)
class CstIbsCbsInfo:
    """The record of a CST IBS/CBS code (cstIbsCbs.R3): code, description and validity (DEC-245)."""

    code: str
    description: str
    valid_from: str
    valid_until: str | None


# C-NORM-3: the ASCII space is the only separator. Any other character is invalid (R1).
_SHAPE: Final = Shape(separators=" ", pattern=re.compile(r"[0-9]{3}"), rule="cstIbsCbs.R1")
_BY_CODE: Final = {row.code: row for row in CST_IBS_CBS_CST_IBS_CBS}


def is_valid(value: str) -> bool:
    """Return whether `value` is one of the 18 codes of the table, after R1 (R2)."""
    return get(value) is not None


def get(value: str) -> CstIbsCbsInfo | None:
    """Return the record of a code, or None if it is not one of the 18 codes (R3, C-NULL-1)."""
    s = canonical(value, _SHAPE)
    row = None if s is None else _BY_CODE.get(s)
    if row is None:
        return None
    return CstIbsCbsInfo(row.code, row.description, row.valid_from, row.valid_until)
