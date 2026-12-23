# Copyright 2023-2026 Pietro Bondioli
"""NFS-e access key: 50 characters, a federal identifier and a check digit (nfseKey.R1 to R11)."""

import re
from dataclasses import dataclass
from typing import Final

from brasil_interface._digits import key_check_digit
from brasil_interface._normalise import Shape, Steps, canonical, canonical_or_raise
from brasil_interface.errors import BrasilInterfaceError, ErrorKind

__all__ = [
    "NfseKeyInfo",
    "get_info",
    "is_valid",
    "parse",
]


@dataclass(frozen=True, slots=True)
class NfseKeyInfo:
    """The fields of a valid NFS-e access key (nfseKey.R9, nfseKey.R10)."""

    municipality_code: str
    environment: str
    federal_id_kind: str
    federal_id: str
    number: str
    year_month: str
    series: str
    random_code: str
    check_digit: str


# Letters allowed at 10-21 and 41-49 (R5 to R7). Position 9 is checked in _federal_id_ok (R5).
_SHAPE: Final = Shape(
    separators=" ",
    pattern=re.compile(r"[0-9]{9}[A-Z0-9]{12}[0-9]{19}[A-Z0-9]{9}[0-9]"),
    rule="nfseKey.R4",
    upper=True,
    steps=Steps(
        symbol="nfseKey.R2",
        alphabet="nfseKey.R1",
        length="nfseKey.R1",
        chars=re.compile(r"[A-Z0-9]"),
        size=50,
    ),
)


def _federal_id_ok(s: str) -> bool:
    """Return whether position 9 is 1 (CPF: 000 at 10-12, digits at 13-23) or 2 (CNPJ), R5."""
    kind = s[8]
    if kind == "1":
        return s[9:12] == "000" and s[12:23].isdigit()
    return kind == "2"


def _check_ok(s: str) -> bool:
    """Return whether position 50 is the check digit of the first 49 (nfseKey.R8)."""
    return s[49] == key_check_digit(s[:49])


def _canonical(fn: str, value: object) -> str:
    """Return the canonical key, or raise invalid_input naming the rule broken (R1 to R5)."""
    s = canonical_or_raise(fn, value, _SHAPE)
    if not _federal_id_ok(s):
        msg = f"{fn}: the federal identifier has the wrong shape"
        raise BrasilInterfaceError(ErrorKind.INVALID_INPUT, fn, msg, rule="nfseKey.R5")
    return s


def is_valid(value: str) -> bool:
    """Return whether `value` is an NFS-e access key: shape, federal id and check digit (R8)."""
    s = canonical(value, _SHAPE)
    return s is not None and _federal_id_ok(s) and _check_ok(s)


def parse(value: str) -> str:
    """Return the 50-character canonical form (nfseKey.R11)."""
    return _canonical("nfseKey.parse", value)


def get_info(value: str) -> NfseKeyInfo:
    """Return the fields of a valid NFS-e access key (nfseKey.R9, nfseKey.R10)."""
    s = _canonical("nfseKey.getInfo", value)
    if not _check_ok(s):
        raise BrasilInterfaceError(
            ErrorKind.INVALID_CHECK_DIGIT,
            "nfseKey.getInfo",
            "nfseKey.getInfo: check digit does not match",
            rule="nfseKey.R8",
        )
    return NfseKeyInfo(
        municipality_code=s[0:7],
        environment=s[7],
        federal_id_kind=s[8],
        federal_id=s[9:23],
        number=s[23:36],
        year_month=f"20{s[36:38]}-{s[38:40]}",
        series=s[40:45],
        random_code=s[45:49],
        check_digit=s[49],
    )
