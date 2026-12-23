# Copyright 2023-2026 Pietro Bondioli
"""NCM, the goods nomenclature item: 8 digits as NNNN.NN.NN (ncm.R1 to R3)."""

import re
from typing import Final

from brasil_interface._data_ncm_ncm import NCM_NCM
from brasil_interface._digits import mask
from brasil_interface._normalise import Shape, bounded, canonical, canonical_or_raise
from brasil_interface.errors import BrasilInterfaceError, ErrorKind

__all__ = ["format", "is_valid", "parse"]

# C-NORM-3: the space is a separator anywhere. A dot is one only in its printed places (DEC-244).
_SHAPE: Final = Shape(separators=". ", pattern=re.compile(r"[0-9]{8}"), rule="ncm.R1")
_PRINTED_DOTS: Final = (4, 7)
_CODE_LENGTH: Final = 8
_ITEMS: Final = frozenset(row.code.replace(".", "") for row in NCM_NCM)


def _dot_out_of_place(value: object) -> bool:
    """Return whether a complete code has a dot outside its printed places (R3).

    A complete code has eight characters once the spaces and dots are removed. Another length is
    judged by its length (R1). Spaces do not count.
    """
    text = bounded(value)
    if text is None:
        return False
    chars = list(text.replace(" ", ""))
    dots = tuple(i for i, c in enumerate(chars) if c == ".")
    complete = len(chars) - len(dots) == _CODE_LENGTH
    return complete and bool(dots) and dots != _PRINTED_DOTS


def _checked(fn: str, value: object) -> str:
    """Return the 8-digit form, or raise invalid_input: R3 for a misplaced dot, else R1."""
    if _dot_out_of_place(value):
        msg = f"{fn}: value has the wrong shape"
        raise BrasilInterfaceError(ErrorKind.INVALID_INPUT, fn, msg, rule="ncm.R3")
    return canonical_or_raise(fn, value, _SHAPE)


def is_valid(value: str) -> bool:
    """Return whether `value` is one of the 10,516 items of the table, after R1 and R3 (R2)."""
    if _dot_out_of_place(value):
        return False
    s = canonical(value, _SHAPE)
    return s is not None and s in _ITEMS


def format(value: str) -> str:
    """Return the item as `NNNN.NN.NN` (R3). Membership in the table is not checked."""
    return mask("dddd.dd.dd", _checked("ncm.format", value))


def parse(value: str) -> str:
    """Return the 8-digit canonical form (R3). Membership in the table is not checked."""
    return _checked("ncm.parse", value)
