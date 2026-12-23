# Copyright 2023-2026 Pietro Bondioli
"""NBS, the national services nomenclature code: 9 digits, first 1, 915 codes (nbs.R1 to nbs.R4)."""

import re
from dataclasses import dataclass
from typing import Final

from brasil_interface._data_nbs_codes import NBS_CODES
from brasil_interface._digits import mask
from brasil_interface._normalise import Shape, canonical, canonical_or_raise

__all__ = ["NbsInfo", "format", "get", "is_valid", "parse"]


@dataclass(frozen=True, slots=True)
class NbsInfo:
    """The record of an NBS code (nbs.R3): the code and the title printed on its row."""

    code: str
    title: str


# C-NORM-3: the dot and the space are removed. Nine digits, the first of them 1 (R1, R4).
_SHAPE: Final = Shape(separators=". ", pattern=re.compile(r"1[0-9]{8}"), rule="nbs.R4")
_BY_CODE: Final = {row.code: row for row in NBS_CODES}


def is_valid(value: str) -> bool:
    """Return whether `value` is one of the 915 codes of the table (R2)."""
    return get(value) is not None


def get(value: str) -> NbsInfo | None:
    """Return the record of a code, or None if it is not one of the 915 codes (R3, C-NULL-1)."""
    s = canonical(value, _SHAPE)
    row = None if s is None else _BY_CODE.get(s)
    if row is None:
        return None
    return NbsInfo(row.code, row.title)


def format(value: str) -> str:
    """Return the code as `N.NNNN.NN.NN` (R4)."""
    return mask("d.dddd.dd.dd", canonical_or_raise("nbs.format", value, _SHAPE))


def parse(value: str) -> str:
    """Return the nine-digit canonical form, without checking the table (R4)."""
    return canonical_or_raise("nbs.parse", value, _SHAPE)
