# Copyright 2023-2026 Pietro Bondioli
"""The UF argument and option, shared by every domain that takes one (C-NORM-9)."""

import re
from typing import Final

from brasil_interface._normalise import trim
from brasil_interface.errors import bad_argument

UFS: Final = frozenset(
    [
        "AC",
        "AL",
        "AP",
        "AM",
        "BA",
        "CE",
        "DF",
        "ES",
        "GO",
        "MA",
        "MT",
        "MS",
        "MG",
        "PA",
        "PB",
        "PR",
        "PE",
        "PI",
        "RJ",
        "RN",
        "RS",
        "RO",
        "RR",
        "SC",
        "SP",
        "SE",
        "TO",
    ],
)
# Checked before folding: upper() would turn U+017F into S.
TWO_LETTERS: Final = re.compile(r"[A-Za-z]{2}")


def uf_of(fn: str, value: object, rule: str = "C-NORM-9") -> str:
    """Return the canonical UF, or raise invalid_argument naming `rule`."""
    code = trim(value) if isinstance(value, str) else ""
    uf = code.upper()
    if TWO_LETTERS.fullmatch(code) is None or uf not in UFS:
        raise bad_argument(fn, "uf", rule, "uf is not one of the 27 codes")
    return uf
