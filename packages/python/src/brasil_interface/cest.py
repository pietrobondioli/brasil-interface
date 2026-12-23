# Copyright 2023-2026 Pietro Bondioli
"""CEST, the tax substitution code: 7 digits as SS.III.SS, with its items (cest.R1 to R9)."""

import re
from dataclasses import dataclass
from typing import Final

from brasil_interface._data_cest_cest import CEST_CEST, CestCestRow
from brasil_interface._data_cest_segments import CEST_SEGMENTS
from brasil_interface._digits import mask
from brasil_interface._normalise import MAX_CODE_POINTS, Shape, canonical, trim
from brasil_interface.errors import BrasilInterfaceError, ErrorKind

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
_SHAPE: Final = Shape(separators=". ", pattern=re.compile(r"[0-9]{7}"), rule="cest.R1")
_SEGMENTS: Final = dict(CEST_SEGMENTS)
_ROWS: Final[dict[str, list[CestCestRow]]] = {}
for _row in CEST_CEST:
    _ROWS.setdefault(_row.cest.replace(".", ""), []).append(_row)


def _rule(value: object) -> str:
    """Return the rule a bad value breaks: R3 for a symbol, else R1 for the length or a letter."""
    if not isinstance(value, str) or len(value) > MAX_CODE_POINTS:
        return "cest.R1"
    bare = "".join(c for c in trim(value) if c not in _SHAPE.separators)
    return "cest.R1" if all(c.isalnum() for c in bare) else "cest.R3"


def _canonical(fn: str, value: object) -> str:
    """Return the 7-digit form, or raise invalid_input naming the rule the value breaks."""
    s = canonical(value, _SHAPE)
    if s is None:
        msg = f"{fn}: value has the wrong shape"
        raise BrasilInterfaceError(ErrorKind.INVALID_INPUT, fn, msg, rule=_rule(value))
    return s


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
    items: dict[tuple[str, str], CestItem] = {}
    for row in rows:
        new = CestItem(row.anexo, row.item, [], row.descricao)
        item = items.setdefault((row.anexo, row.item), new)
        if row.ncm is not None:
            item.ncm.append(row.ncm)
    return CestInfo(s, segment, list(items.values()))


def format(value: str) -> str:
    """Return the 7 digits as `SS.III.SS` (R7). Segments and items are not checked (C-SIG-2)."""
    return mask("dd.ddd.dd", _canonical("cest.format", value))


def parse(value: str) -> str:
    """Return the 7-digit canonical form (R8). Segments and items are not checked (C-SIG-2)."""
    return _canonical("cest.parse", value)
