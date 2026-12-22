# Copyright 2023-2026 Pietro Bondioli
"""CEST, the tax substitution code: 7 digits as SS.III.SS (cest.R1 to cest.R8).

Only format and parse. is_valid and get wait for the item table, which is not built yet.
"""

import re
from typing import Final

from brasil_interface._digits import mask
from brasil_interface._normalise import MAX_CODE_POINTS, Shape, canonical, trim
from brasil_interface.errors import BrasilInterfaceError, ErrorKind

__all__ = ["format", "parse"]

# C-NORM-3: the dot and the space are removed. Seven ASCII digits remain (R1, R2, R3).
_SHAPE: Final = Shape(separators=". ", pattern=re.compile(r"[0-9]{7}"), rule="cest.R1")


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


def format(value: str) -> str:
    """Return the 7 digits as `SS.III.SS` (R7). Segments and items are not checked (C-SIG-2)."""
    return mask("dd.ddd.dd", _canonical("cest.format", value))


def parse(value: str) -> str:
    """Return the 7-digit canonical form (R8). Segments and items are not checked (C-SIG-2)."""
    return _canonical("cest.parse", value)
