# Copyright 2023-2026 Pietro Bondioli
"""Municipalities by IBGE code and by name within a UF (municipality.R1 to R8)."""

import re
import string
from dataclasses import dataclass
from typing import Final

from brasil_interface._data_municipality_municipalities import MUNICIPALITY_MUNICIPALITIES
from brasil_interface._normalise import Shape, bounded, canonical, collapse
from brasil_interface._uf import uf_of

__all__ = [
    "MunicipalityInfo",
    "get_by_code",
    "get_code_by_name",
]


@dataclass(frozen=True, slots=True)
class MunicipalityInfo:
    """One municipality: its 7-digit IBGE code, its name and its UF."""

    code: str
    name: str
    uf: str


_CODE: Final = Shape(separators="", pattern=re.compile(r"[0-9]{7}"), rule="municipality.R1")
# Accented letters that fold to their base letter (C-NORM-10), upper case included.
_ACCENTS: Final = {
    "a": "áàâãäÁÀÂÃÄ",
    "c": "çÇ",
    "e": "éêÉÊ",
    "i": "íÍ",
    "o": "óôõÓÔÕ",
    "u": "úüÚÜ",
}
_BASE: Final = {c: base for base, letters in _ACCENTS.items() for c in letters}
_ASCII_LOWER: Final = str.maketrans(string.ascii_uppercase, string.ascii_lowercase)


def _fold(name: str) -> str:
    """Return the form names are compared in: single spaces, no accents (municipality.R3)."""
    return "".join(_BASE.get(c, c) for c in collapse(name).translate(_ASCII_LOWER))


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
    key = _fold(wanted)
    for row in MUNICIPALITY_MUNICIPALITIES:
        if row.uf == state and _fold(row.name) == key:
            return row.code
    return None
