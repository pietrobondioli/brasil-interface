# Copyright 2023-2026 Pietro Bondioli
"""CEST, the tax substitution code: 7 digits as SS.III.SS, with its items (cest.R1 to R9)."""

import re
from dataclasses import dataclass
from typing import Final

from brasil_interface._data_cest_cest import CEST_CEST, CestCestRow
from brasil_interface._data_cest_segments import CEST_SEGMENTS
from brasil_interface._digits import mask
from brasil_interface._normalise import Shape, Steps, canonical, canonical_or_raise

__all__ = ["CestInfo", "CestItem", "format", "get", "is_valid", "parse"]


@dataclass(frozen=True, slots=True)
class CestItem:
    """One item in force of a CEST code (cest.R6): annex, item, NCM as printed, description."""

    annex: str
    item: str
    ncm: list[str]
    description: str


@dataclass(frozen=True, slots=True)
class CestInfo:
    """The record of a CEST code (cest.R6): the code, the segment name and the items in force."""

    cest: str
    segment: str
    items: list[CestItem]


# C-NORM-3: the dot and the space are removed. Seven ASCII digits remain (R1, R2, R3).
_SHAPE: Final = Shape(
    separators=". ",
    pattern=re.compile(r"[0-9]{7}"),
    rule="cest.R1",
    steps=Steps(
        symbol="cest.R3",
        alphabet="cest.R1",
        length="cest.R1",
        chars=re.compile(r"[0-9]"),
    ),
)
_SEGMENTS: Final = dict(CEST_SEGMENTS)
# The rows of each code, built once: the table is already in annex and item order (cest_data.py).
_ROWS: Final[dict[str, list[CestCestRow]]] = {}
for _row in CEST_CEST:
    _ROWS.setdefault(_row.cest.replace(".", ""), []).append(_row)


def is_valid(value: str) -> bool:
    """Return whether `value` is an item in force in the table of 22/12/2026 (R1 to R5)."""
    return get(value) is not None


def get(value: str) -> CestInfo | None:
    """Return the record of a code, or None when it is not an item in force (R4, R5, C-NULL-1)."""
    s = canonical(value, _SHAPE)
    if s is None:
        return None
    segment = _SEGMENTS.get(s[:2])
    rows = _ROWS.get(s)
    if segment is None or rows is None:
        return None
    return CestInfo(s, segment, [CestItem(r.anexo, r.item, list(r.ncm), r.descricao) for r in rows])


def format(value: str) -> str:
    """Return the 7 digits as `SS.III.SS` (R7). Segments and items are not checked (C-SIG-2)."""
    return mask("dd.ddd.dd", canonical_or_raise("cest.format", value, _SHAPE))


def parse(value: str) -> str:
    """Return the 7-digit canonical form (R8). Segments and items are not checked (C-SIG-2)."""
    return canonical_or_raise("cest.parse", value, _SHAPE)
