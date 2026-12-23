# Copyright 2023-2026 Pietro Bondioli
"""DDD area codes and the municipality code to DDD lookup (areaCode.R1 to R4)."""

import re
from dataclasses import dataclass
from typing import Final

from brasil_interface._data_area_code_area_codes import AREA_CODE_AREA_CODES
from brasil_interface._normalise import Shape, canonical, canonical_or_raise
from brasil_interface._uf import uf_of
from brasil_interface.errors import BrasilInterfaceError, ErrorKind

__all__ = [
    "AreaCodeInfo",
    "get_by_municipality_code",
    "get_info",
    "list_by_state",
]


@dataclass(frozen=True, slots=True)
class AreaCodeInfo:
    """One DDD and the UFs it covers: one or two, sorted, no repeats."""

    ddd: str
    states: list[str]


_CODE: Final = Shape(separators=" ", pattern=re.compile(r"[0-9]{7}"), rule="areaCode.R3")
_DDD: Final = Shape(separators=" ", pattern=re.compile(r"[0-9]{2}"), rule="areaCode.R4")


def get_by_municipality_code(code: str) -> str | None:
    """Return the DDD of the municipality with this IBGE code, or None. Never raises."""
    s = canonical(code, _CODE)
    for row in AREA_CODE_AREA_CODES:
        if row.code == s:
            return row.ddd
    return None


def get_info(ddd: str) -> AreaCodeInfo:
    """Return the DDD with its UFs. A value that is not one of the 67 DDDs raises (areaCode.R1)."""
    s = canonical_or_raise("areaCode.getInfo", ddd, _DDD)
    states = sorted({row.uf for row in AREA_CODE_AREA_CODES if row.ddd == s})
    if not states:
        raise BrasilInterfaceError(
            ErrorKind.INVALID_INPUT,
            "areaCode.getInfo",
            "areaCode.getInfo: not one of the 67 DDDs",
            rule="areaCode.R1",
        )
    return AreaCodeInfo(ddd=s, states=states)


def list_by_state(uf: str) -> list[str]:
    """Return the DDDs with a current municipality in the UF, sorted (areaCode.R2)."""
    state = uf_of("areaCode.listByState", uf)
    return sorted({row.ddd for row in AREA_CODE_AREA_CODES if row.uf == state})
