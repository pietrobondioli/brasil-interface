# Copyright 2023-2026 Pietro Bondioli
"""CSOSN: the 10 codes of Annex III-A of the Simples Nacional (csosn.R1 to csosn.R5)."""

import re
from typing import Final

from brasil_interface._normalise import Shape, canonical

__all__ = ["is_valid"]

# The 10 codes of Annex III-A (R3). Spaces are removed anywhere (R2, C-NORM-3).
# CRT is not checked (R4).
_SHAPE: Final = Shape(
    separators=" ",
    pattern=re.compile(r"(?:101|102|103|201|202|203|300|400|500|900)"),
    rule="csosn.R3",
)


def is_valid(value: str) -> bool:
    """Return whether the value is one of the 10 CSOSN codes of Annex III-A (R5). Never raises."""
    return canonical(value, _SHAPE) is not None
