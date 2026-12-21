# Copyright 2023-2026 Pietro Bondioli
"""The UF argument and option, shared by every domain that takes one (C-NORM-9)."""

import re
from typing import Final

from brasil_interface._normalise import bounded
from brasil_interface.errors import BrasilInterfaceError, ErrorKind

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


def uf_of(fn: str, value: object) -> str:
    """Return the canonical UF, or raise invalid_argument."""
    code = bounded(value) or ""
    uf = code.upper()
    if TWO_LETTERS.fullmatch(code) is None or uf not in UFS:
        msg = f"{fn}: uf is not one of the 27 codes"
        raise BrasilInterfaceError(ErrorKind.INVALID_ARGUMENT, fn, msg)
    return uf
