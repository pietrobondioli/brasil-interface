# Copyright 2023-2026 Pietro Bondioli
"""CID-10: a code of the CID-10 list, 3 or 4 characters (cid10.R1 to cid10.R6)."""

import re
from dataclasses import dataclass
from typing import Final

from brasil_interface._data_cid10_cid10 import CID10_CID10
from brasil_interface._normalise import Shape, Steps, canonical, canonical_or_raise

__all__ = [
    "Cid10Info",
    "format",
    "get",
    "is_valid",
    "parse",
]

_FULL_LENGTH: Final = 4  # a subcategory, with its subdivision digit

_SHAPE: Final = Shape(
    separators=". ",
    pattern=re.compile(r"[A-Z][0-9]{2}[0-9]?"),
    rule="cid10.R1",
    upper=True,
    steps=Steps(
        symbol="cid10.R2",
        alphabet="cid10.R1",
        length="cid10.R1",
        chars=re.compile(r"[A-Z0-9]"),
        size=_FULL_LENGTH,
    ),
)


@dataclass(frozen=True, slots=True)
class Cid10Info:
    """One CID-10 code, as `get` returns it. A flag is None when the source leaves it empty."""

    code: str
    description: str
    classif: str | None
    restr_sexo: str | None
    causa_obito: str | None


def is_valid(value: str) -> bool:
    """Return whether `value` is a code of the CID-10 list (cid10.R1 to R3).

    Never raises for the value.
    """
    s = canonical(value, _SHAPE)
    return s is not None and any(row.code == s for row in CID10_CID10)


def format(value: str) -> str:
    """Return `AAA.D` for 4 characters and `AAA` for 3. No list check. Raises invalid_input."""
    s = canonical_or_raise("cid10.format", value, _SHAPE)
    return f"{s[:3]}.{s[3:]}" if len(s) == _FULL_LENGTH else s


def parse(value: str) -> str:
    """Return the canonical form, `AAA` or `AAAD`, with no dot. No list check (invalid_input)."""
    return canonical_or_raise("cid10.parse", value, _SHAPE)


def get(value: str) -> Cid10Info | None:
    """Return the record of a code in the list, or None if absent or malformed (C-NULL-1)."""
    s = canonical(value, _SHAPE)
    for row in CID10_CID10:
        if row.code == s:
            return Cid10Info(
                row.code,
                row.description,
                row.classif,
                row.restr_sexo,
                row.causa_obito,
            )
    return None
