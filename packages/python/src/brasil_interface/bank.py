# Copyright 2023-2026 Pietro Bondioli
"""Bank: the STR participants (ISPB, clearing code, names, start date) (bank.R1 to bank.R8)."""

import builtins
import re
from dataclasses import dataclass
from typing import Final

from brasil_interface._data_bank_banks import BANK_BANKS, BankBanksRow
from brasil_interface._normalise import Shape, canonical

__all__ = [
    "BankInfo",
    "get_by_code",
    "get_by_ispb",
    "list",
]

_CODE: Final = Shape(separators=" ", pattern=re.compile(r"[0-9]{3}"), rule="bank.R2")
_ISPB: Final = Shape(separators=" ", pattern=re.compile(r"[0-9]{8}"), rule="bank.R2")


@dataclass(frozen=True, slots=True)
class BankInfo:
    """One participant of the STR, as the lookups and `list` return it (bank.R8)."""

    ispb: str
    short_name: str
    code: str | None
    participates_in_compe: bool
    main_access: str
    full_name: str
    start_date: str


def _info(row: BankBanksRow) -> BankInfo:
    """Return the record of a generated row; `Sim` becomes True."""
    return BankInfo(
        ispb=row.ispb,
        short_name=row.short_name,
        code=row.code,
        participates_in_compe=row.participates_in_compe == "Sim",
        main_access=row.main_access,
        full_name=row.full_name,
        start_date=row.start_date,
    )


def get_by_code(code: str) -> BankInfo | None:
    """Return the participant with this 3-digit clearing code, or None (C-NULL-1)."""
    s = canonical(code, _CODE)
    if s is None:
        return None
    for row in BANK_BANKS:
        if row.code == s:
            return _info(row)
    return None


def get_by_ispb(ispb: str) -> BankInfo | None:
    """Return the participant with this 8-digit ISPB, or None (C-NULL-1)."""
    s = canonical(ispb, _ISPB)
    for row in BANK_BANKS:
        if row.ispb == s:
            return _info(row)
    return None


def list() -> builtins.list[BankInfo]:
    """Return all 474 participants, in ascending ISPB order (bank.R7)."""
    return [_info(row) for row in BANK_BANKS]
