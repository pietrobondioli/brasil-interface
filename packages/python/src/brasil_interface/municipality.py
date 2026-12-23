# Copyright 2023-2026 Pietro Bondioli
"""Municipalities by IBGE code and by name within a UF (municipality.R1 to R8)."""

import builtins
import re
from dataclasses import dataclass
from typing import Final

from brasil_interface._data_municipality_area_codes import MUNICIPALITY_AREA_CODES
from brasil_interface._data_municipality_municipalities import MUNICIPALITY_MUNICIPALITIES
from brasil_interface._normalise import Shape, bounded, canonical, canonical_or_raise, fold_name
from brasil_interface._uf import uf_of
from brasil_interface.errors import BrasilInterfaceError, ErrorKind

__all__ = [
    "MunicipalityInfo",
    "get_by_code",
    "get_code_by_name",
    "list",
    "list_by_area_code",
]


@dataclass(frozen=True, slots=True)
class MunicipalityInfo:
    """One municipality: its 7-digit IBGE code, its name and its UF."""

    code: str
    name: str
    uf: str


_CODE: Final = Shape(separators="", pattern=re.compile(r"[0-9]{7}"), rule="municipality.R1")
_DDD: Final = Shape(separators="", pattern=re.compile(r"[0-9]{2}"), rule="municipality.R11")


def get_by_code(code: str) -> MunicipalityInfo | None:
    """Return the municipality with this IBGE code, or None. Never raises for the key."""
    s = canonical(code, _CODE)
    for row in MUNICIPALITY_MUNICIPALITIES:
        if row.code == s:
            return MunicipalityInfo(row.code, row.name, row.uf)
    return None


def get_code_by_name(name: str, uf: str) -> str | None:
    """Return the IBGE code of the municipality called `name` in `uf`, or None. A bad UF raises."""
    state = uf_of("municipality.getCodeByName", uf)
    wanted = bounded(name)
    if not wanted:
        return None
    key = fold_name(wanted)
    for row in MUNICIPALITY_MUNICIPALITIES:
        if row.uf == state and fold_name(row.name) == key:
            return row.code
    return None


def list() -> builtins.list[MunicipalityInfo]:
    """Return every municipality, in code order (municipality.R10)."""
    return [MunicipalityInfo(row.code, row.name, row.uf) for row in MUNICIPALITY_MUNICIPALITIES]


def list_by_area_code(ddd: str) -> builtins.list[MunicipalityInfo]:
    """Return the current municipalities of one DDD, in code order (municipality.R11).

    A value that is not one of the 67 DDDs raises invalid_input (municipality.R11).
    """
    s = canonical_or_raise("municipality.listByAreaCode", ddd, _DDD)
    codes = {row.code for row in MUNICIPALITY_AREA_CODES if row.ddd == s}
    if not codes:
        raise BrasilInterfaceError(
            ErrorKind.INVALID_INPUT,
            "municipality.listByAreaCode",
            "municipality.listByAreaCode: not one of the 67 DDDs",
            rule="municipality.R11",
        )
    return [
        MunicipalityInfo(row.code, row.name, row.uf)
        for row in MUNICIPALITY_MUNICIPALITIES
        if row.code in codes
    ]
