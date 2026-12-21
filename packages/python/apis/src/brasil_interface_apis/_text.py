# Copyright 2023-2026 Pietro Bondioli
"""Arguments of the clients: trimming, UF and IBGE code (C-NORM-2, C-NORM-9, ibge.R2)."""

import re
from typing import Final

from brasil_interface_apis.errors import ApiErrorKind, BrasilInterfaceApiError

# Unicode White_Space (C-NORM-2), spelled out. Plain str.strip() also removes U+001C to U+001F.
WHITE_SPACE: Final = "".join(
    map(
        chr,
        [
            *range(0x09, 0x0E),
            0x20,
            0x85,
            0xA0,
            0x1680,
            *range(0x2000, 0x200B),
            0x2028,
            0x2029,
            0x202F,
            0x205F,
            0x3000,
        ],
    ),
)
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
SEVEN_DIGITS: Final = re.compile(r"[0-9]{7}")


def trim(value: object) -> str:
    """Return `value` without the C-NORM-2 spaces at its ends, or "" when it is not a string."""
    return value.strip(WHITE_SPACE) if isinstance(value, str) else ""


def uf_of(fn: str, value: object) -> str:
    """Return the canonical UF, or raise invalid_argument (C-NORM-9)."""
    code = trim(value)
    uf = code.upper()
    if TWO_LETTERS.fullmatch(code) is None or uf not in UFS:
        msg = f"{fn}: uf is not one of the 27 codes"
        raise BrasilInterfaceApiError(ApiErrorKind.INVALID_ARGUMENT, fn, msg)
    return uf


def code_of(fn: str, value: object) -> str:
    """Return a code of seven ASCII digits, or raise invalid_argument (ibge.R2)."""
    code = trim(value)
    if SEVEN_DIGITS.fullmatch(code) is None:
        msg = f"{fn}: code is not 7 digits"
        raise BrasilInterfaceApiError(ApiErrorKind.INVALID_ARGUMENT, fn, msg)
    return code
