# Copyright 2023-2026 Pietro Bondioli
"""Arguments of the clients: trimming, UF and IBGE code (C-NORM-2, C-NORM-9, ibge.R2)."""

import re
from typing import Final

from brasil_interface_apis.errors import bad_argument, bad_input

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
CAP: Final = 256  # C-NORM-8: code points, counted before trim


def trim(value: object) -> str:
    """Return `value` without the C-NORM-2 spaces at its ends, or "" when it is not a string."""
    return value.strip(WHITE_SPACE) if isinstance(value, str) else ""


def check_text(fn: str, field: str, value: object) -> None:
    """Raise invalid_input for a non-string identifier or a lone surrogate (C-NORM-1)."""
    if not isinstance(value, str):
        raise bad_input(fn, field, "C-NORM-1", f"{field} must be a string")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        raise bad_input(fn, field, "C-NORM-1", f"{field} is not valid text") from None


def within_cap(value: object) -> bool:
    """Return whether a text value has at most 256 code points (C-NORM-8), counted before trim."""
    return not isinstance(value, str) or len(value) <= CAP


def uf_of(fn: str, value: object) -> str:
    """Return the canonical UF, or raise invalid_argument (C-NORM-9)."""
    code = trim(value)
    uf = code.upper()
    if TWO_LETTERS.fullmatch(code) is None or uf not in UFS:
        raise bad_argument(fn, "uf", "C-NORM-9", "uf is not one of the 27 codes")
    return uf


def code_of(fn: str, value: object) -> str:
    """Return a code of seven ASCII digits, or raise invalid_argument (ibge.R2, DEC-345)."""
    if not within_cap(value):
        raise bad_argument(fn, "code", "ibge.R2", "code is longer than 256 code points")
    check_text(fn, "code", value)
    code = trim(value).replace(" ", "")
    if SEVEN_DIGITS.fullmatch(code) is None:
        raise bad_argument(fn, "code", "ibge.R2", "code is not 7 digits")
    return code
