# Copyright 2023-2026 Pietro Bondioli
"""CFOP, the fiscal operation code: 4 digits, 619 codes in force (cfop.R1 to cfop.R7)."""

import re
from dataclasses import dataclass
from typing import Final

from brasil_interface._data_cfop_cfop import CFOP_CFOP
from brasil_interface._digits import mask
from brasil_interface._normalise import Shape, Steps, canonical, canonical_or_raise

__all__ = ["CfopInfo", "format", "get", "is_valid", "parse"]


@dataclass(frozen=True, slots=True)
class CfopInfo:
    """The record of a CFOP code (cfop.R4): code, wording in force, direction and destination."""

    code: str
    description: str
    direction: str
    destination: str


# C-NORM-3: the dot and the space are removed. A letter or a symbol is never a digit (R2, R1).
_SHAPE: Final = Shape(
    separators=". ",
    pattern=re.compile(r"[0-9]{4}"),
    rule="cfop.R1",
    steps=Steps(
        symbol="cfop.R2",
        alphabet="cfop.R1",
        length="cfop.R1",
        chars=re.compile(r"[0-9]"),
    ),
)
_BY_CODE: Final = {row.code.replace(".", ""): row for row in CFOP_CFOP}


def is_valid(value: str) -> bool:
    """Return whether `value` is one of the 619 codes of the table, after R1 and R2 (R3)."""
    return get(value) is not None


def get(value: str) -> CfopInfo | None:
    """Return the record of a code, or None if it is not one of the 619 codes (R4, C-NULL-1)."""
    s = canonical(value, _SHAPE)
    row = None if s is None else _BY_CODE.get(s)
    if row is None:
        return None
    return CfopInfo(row.code, row.description, row.direction, row.destination)


def format(value: str) -> str:
    """Return the code as `X.XXX` (R6)."""
    return mask("d.ddd", canonical_or_raise("cfop.format", value, _SHAPE))


def parse(value: str) -> str:
    """Return the 4-digit canonical form, without checking the table (R7)."""
    return canonical_or_raise("cfop.parse", value, _SHAPE)
