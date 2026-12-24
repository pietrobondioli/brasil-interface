# Copyright 2023-2026 Pietro Bondioli
"""ICMS CST: an origin digit from Table A followed by a Table B code in force (cst.R1 to cst.R5)."""

import re
from typing import Final

from brasil_interface._normalise import Shape, canonical

__all__ = ["is_valid"]

# R1 and R3 (origin, digit 0 to 8), R4 (the 15 Table B codes in force).
# Spaces removed anywhere (R2, C-NORM-3).
_SHAPE: Final = Shape(
    separators=" ",
    pattern=re.compile(r"[0-8](?:00|02|10|15|20|30|40|41|50|51|53|60|61|70|90)"),
    rule="cst.R5",
)


def is_valid(value: str) -> bool:
    """Return whether the value is an ICMS CST in force (R5). Never raises because of the value."""
    return canonical(value, _SHAPE) is not None
