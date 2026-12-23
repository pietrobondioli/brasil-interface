# Copyright 2023-2026 Pietro Bondioli
"""Legal nature (natureza jurídica): 92 codes of the TNJ 2021, as NNN-D (legalNature.R1-R14)."""

import builtins
import re
import secrets
from dataclasses import dataclass
from typing import Final

from brasil_interface._data_legal_nature_legal_nature import (
    LEGAL_NATURE_LEGAL_NATURE,
    LegalNatureLegalNatureRow,
)
from brasil_interface._digits import mask
from brasil_interface._normalise import Shape, canonical, canonical_or_raise, trim
from brasil_interface.errors import bad_argument

__all__ = [
    "LegalNatureInfo",
    "format",
    "generate",
    "get",
    "get_description",
    "is_valid",
    "list",
    "list_by_category",
    "parse",
]


@dataclass(frozen=True, slots=True)
class LegalNatureInfo:
    """The record of a code (legalNature.R9, R10): code, printed name and category."""

    code: str
    description: str
    category: str


# C-NORM-3: the hyphen and the space go. Four ASCII digits remain (R8).
_SHAPE: Final = Shape(separators="- ", pattern=re.compile(r"[0-9]{4}"), rule="legalNature.R8")
_BY_CODE: Final = {row.code: row for row in LEGAL_NATURE_LEGAL_NATURE}
_CATEGORY: Final = re.compile(r"[1-5]")


def _info(row: LegalNatureLegalNatureRow) -> LegalNatureInfo:
    """Return the record of a generated row."""
    return LegalNatureInfo(row.code, row.description, row.category)


def is_valid(value: str) -> bool:
    """Return whether `value` is one of the 92 codes, after R6 and R8 (R3, R9). Never raises."""
    return get(value) is not None


def get(value: str) -> LegalNatureInfo | None:
    """Return the record of a code, or None when it is not in the table (R4, C-NULL-1)."""
    s = canonical(value, _SHAPE)
    row = None if s is None else _BY_CODE.get(s)
    return None if row is None else _info(row)


def get_description(value: str) -> str | None:
    """Return the name of a code, or None when it is not in the table (R4, C-NULL-1)."""
    info = get(value)
    return None if info is None else info.description


def format(value: str) -> str:
    """Return the code as `NNN-D` (R12). Shape only: it does not check the table (C-SIG-2)."""
    return mask("ddd-d", canonical_or_raise("legalNature.format", value, _SHAPE))


def parse(value: str) -> str:
    """Return the 4-digit canonical form (R12). Shape only (C-SIG-2)."""
    return canonical_or_raise("legalNature.parse", value, _SHAPE)


def generate() -> str:
    """Return one of the 92 codes in canonical form (R13). Test data only."""
    return LEGAL_NATURE_LEGAL_NATURE[secrets.randbelow(len(LEGAL_NATURE_LEGAL_NATURE))].code


def list() -> builtins.list[LegalNatureInfo]:
    """Return the 92 codes, in ascending code order (R5, R14)."""
    return [_info(row) for row in LEGAL_NATURE_LEGAL_NATURE]


def list_by_category(category: object) -> builtins.list[LegalNatureInfo]:
    """Return the codes of one category, the first digit (R10, R14). Other values raise."""
    fn = "legalNature.listByCategory"
    digit = trim(category) if isinstance(category, str) else ""
    if _CATEGORY.fullmatch(digit) is None:
        raise bad_argument(fn, "category", "legalNature.R10", "category must be 1, 2, 3, 4 or 5")
    return [_info(row) for row in LEGAL_NATURE_LEGAL_NATURE if row.category == digit]
