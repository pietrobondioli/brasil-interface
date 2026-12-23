# Copyright 2023-2026 Pietro Bondioli
"""Federative units: IBGE code, abbreviation, name, region and UTC offset (state.R1 to R12)."""

import builtins
import re
from dataclasses import dataclass
from typing import Final

from brasil_interface._data import STATE_REGIONS
from brasil_interface._data_state_states import STATE_STATES, StateStatesRow
from brasil_interface._normalise import Shape, bounded, canonical, fold_name, trim
from brasil_interface._uf import uf_of
from brasil_interface.errors import BrasilInterfaceError, ErrorKind, bad_argument

__all__ = [
    "RegionInfo",
    "StateInfo",
    "get_by_ibge_code",
    "get_capital",
    "get_code_by_name",
    "get_name_by_code",
    "get_regions",
    "get_timezone",
    "list",
    "list_by_region",
]

_CODE: Final = Shape(separators="", pattern=re.compile(r"[0-9]{2}"), rule="state.R4")
_BY_UF: Final = {row.uf: row for row in STATE_STATES}


@dataclass(frozen=True, slots=True)
class StateInfo:
    """One UF: its 2-digit IBGE code, abbreviation, name and region code (state.R1 to R3)."""

    ibge_code: str
    uf: str
    name: str
    region: str


@dataclass(frozen=True, slots=True)
class RegionInfo:
    """One region: its code (N, NE, SE, S or CO) and its name (state.R3)."""

    code: str
    name: str


def _info(row: StateStatesRow) -> StateInfo:
    """Return the record of a generated row (the timezone is not part of the record)."""
    return StateInfo(row.ibge_code, row.uf, row.name, row.region)


def get_by_ibge_code(code: str) -> StateInfo | None:
    """Return the UF with this 2-digit IBGE code, or None. Never raises for the key (C-NULL-1)."""
    s = canonical(code, _CODE)
    for row in STATE_STATES:
        if row.ibge_code == s:
            return _info(row)
    return None


def get_name_by_code(code: str) -> str | None:
    """Return the name of the UF with this IBGE code, or None (C-NULL-1)."""
    info = get_by_ibge_code(code)
    return None if info is None else info.name


def get_code_by_name(name: str) -> str | None:
    """Return the IBGE code of the UF with this name, accents and case ignored, or None."""
    key = fold_name(bounded(name) or "")
    for row in STATE_STATES:
        if fold_name(row.name) == key:
            return row.ibge_code
    return None


def get_timezone(uf: str) -> str:
    """Return the UTC offset of the UF, as `-HH:MM`. Raises for an unknown UF and for AM."""
    row = _BY_UF[uf_of("state.getTimezone", uf, "state.R5")]
    if row.timezone is None:
        msg = "state.getTimezone: AM has two offsets and no municipality table (DEC-118)"
        raise BrasilInterfaceError(
            ErrorKind.UNSUPPORTED,
            "state.getTimezone",
            msg,
            rule="state.R11",
        )
    return row.timezone


def get_capital(uf: str) -> str:
    """Return the capital municipality of the UF (state.R13). Raises for an unknown UF (R5)."""
    return _BY_UF[uf_of("state.getCapital", uf, "state.R5")].capital


def list() -> builtins.list[StateInfo]:
    """Return the 27 UFs, in ascending IBGE code order (state.R1)."""
    return [_info(row) for row in STATE_STATES]


def list_by_region(region: object) -> builtins.list[StateInfo]:
    """Return the UFs of one region, N, NE, SE, S or CO, in IBGE code order. Other values raise."""
    code = trim(region) if isinstance(region, str) else ""
    key = code.upper() if code.isascii() else code
    if key not in STATE_REGIONS:
        fn = "state.listByRegion"
        msg = "state.listByRegion: region is not one of N, NE, SE, S, CO"
        raise bad_argument(fn, "region", "state.R6", msg)
    return [_info(row) for row in STATE_STATES if row.region == key]


def get_regions() -> builtins.list[RegionInfo]:
    """Return the five regions, in code order (state.R3)."""
    return [RegionInfo(code, name) for code, name in STATE_REGIONS.items()]
