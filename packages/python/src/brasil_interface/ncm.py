# Copyright 2023-2026 Pietro Bondioli
"""NCM, the goods nomenclature item: 8 digits as NNNN.NN.NN (ncm.R1 to R3)."""

import re
from typing import Final

from brasil_interface._data_ncm_ncm import NCM_NCM
from brasil_interface._digits import mask
from brasil_interface._normalise import Shape, canonical
from brasil_interface.errors import BrasilInterfaceError, ErrorKind

__all__ = ["format", "is_valid", "parse"]

# C-NORM-3: the dot and the space are removed, at any position. A letter or a symbol is invalid.
_SHAPE: Final = Shape(separators=". ", pattern=re.compile(r"[0-9]{8}"), rule="ncm.R1")
_ITEMS: Final = frozenset(row.code.replace(".", "") for row in NCM_NCM)


def _canonical(fn: str, value: object) -> str:
    """Return the 8-digit form, or raise invalid_input with R1 (DEC-242) for a wrong shape."""
    s = canonical(value, _SHAPE)
    if s is None:
        msg = f"{fn}: value has the wrong shape"
        raise BrasilInterfaceError(ErrorKind.INVALID_INPUT, fn, msg, rule="ncm.R1")
    return s


def is_valid(value: str) -> bool:
    """Return whether `value` is one of the 10,516 items of the table, after R1 (R2)."""
    s = canonical(value, _SHAPE)
    return s is not None and s in _ITEMS


def format(value: str) -> str:
    """Return the item as `NNNN.NN.NN` (R3). Membership in the table is not checked."""
    return mask("dddd.dd.dd", _canonical("ncm.format", value))


def parse(value: str) -> str:
    """Return the 8-digit canonical form (R3). Membership in the table is not checked."""
    return _canonical("ncm.parse", value)
