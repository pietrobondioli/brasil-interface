# Copyright 2023-2026 Pietro Bondioli
"""Pix keys: phone, e-mail, CPF, CNPJ and random formats (pixKey.R1 to R9). Format only."""

import re
from dataclasses import dataclass
from typing import Final

from brasil_interface._data_pix_key_area_codes import PIX_KEY_AREA_CODES
from brasil_interface._digits import all_same, char_value, mod11, weighted_sum
from brasil_interface._normalise import bounded
from brasil_interface.errors import BrasilInterfaceError, ErrorKind

__all__ = ["PixKeyInfo", "get_info", "is_valid"]


@dataclass(frozen=True, slots=True)
class PixKeyInfo:
    """The type of a valid Pix key: phone, email, cpf, cnpj or random."""

    type: str


_FN: Final = "pixKey.getInfo"
# pixKey.R2: the DDD must be one of the 67 codes of the table (strict mode, DEC-65).
_DDDS: Final = frozenset(row[0] for row in PIX_KEY_AREA_CODES)
_PHONE: Final = re.compile(r"\+55[1-9]{2}9[0-9]{8}")
# DEC-304: printable ASCII with no space; the "@" is checked by R9 on its own.
_EMAIL: Final = re.compile(r"[!-~]+")
_EMAIL_MAX: Final = 77
_CPF_LEN: Final = 11
_CNPJ_LEN: Final = 14
_RANDOM_LEN: Final = 36
_CPF: Final = re.compile(r"[0-9]{11}")
_CNPJ: Final = re.compile(r"[0-9A-Z]{14}")
_RANDOM: Final = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_CPF_DV1: Final = (10, 9, 8, 7, 6, 5, 4, 3, 2)
_CPF_DV2: Final = (11, 10, 9, 8, 7, 6, 5, 4, 3, 2)
_CNPJ_DV1: Final = (5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)
_CNPJ_DV2: Final = (6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)


def _cpf_ok(s: str) -> bool:
    """Return whether 11 digits, not all the same, carry the two CPF check digits (R4). DEC-303."""
    return (
        _CPF.fullmatch(s) is not None
        and not all_same(s)
        and mod11(weighted_sum(s[:9], _CPF_DV1)) == char_value(s[9])
        and mod11(weighted_sum(s[:10], _CPF_DV2)) == char_value(s[10])
    )


def _cnpj_ok(s: str) -> bool:
    """Return whether 14 characters carry the two check digits of a CNPJ (R5). DEC-303."""
    return (
        _CNPJ.fullmatch(s) is not None
        and mod11(weighted_sum(s[:12], _CNPJ_DV1)) == char_value(s[12])
        and mod11(weighted_sum(s[:13], _CNPJ_DV2)) == char_value(s[13])
    )


def _email_reading(s: str) -> tuple[str, str]:
    """Return the reading of a value with an "@" (R3, R9)."""
    if s.count("@") != 1 or "" in s.split("@"):
        return "", "pixKey.R9"
    ok = _EMAIL.fullmatch(s) is not None and len(s) <= _EMAIL_MAX
    return ("email", "") if ok else ("", "pixKey.R3")


def _id_reading(s: str) -> tuple[str, str]:
    """Return the reading of a value without "+" or "@", by its length (R1, R4 to R6)."""
    if len(s) == _CPF_LEN:
        return ("cpf", "") if _cpf_ok(s) else ("", "pixKey.R4")
    if len(s) == _CNPJ_LEN:
        return ("cnpj", "") if _cnpj_ok(s) else ("", "pixKey.R5")
    if len(s) == _RANDOM_LEN and _RANDOM.fullmatch(s):
        return "random", ""
    return "", "pixKey.R6" if len(s) == _RANDOM_LEN else "pixKey.R1"


def _reading(value: object) -> tuple[str, str]:
    """Return (type, "") for a valid key, or ("", rule) for the rule a value fails."""
    s = bounded(value)
    if s is None:
        return "", "pixKey.R1"
    if s.startswith("+"):
        ok = _PHONE.fullmatch(s) is not None and s[3:5] in _DDDS
        return ("phone", "") if ok else ("", "pixKey.R2")
    if "@" in s:
        return _email_reading(s)
    return _id_reading(s)


def is_valid(value: str) -> bool:
    """Return whether the value is a Pix key of one of the five types. Never raises."""
    return bool(_reading(value)[0])


def get_info(value: str) -> PixKeyInfo:
    """Return the type of a key valid by format. Raises `invalid_input` with the rule it fails."""
    kind, rule = _reading(value)
    if not kind:
        msg = f"{_FN}: the value is not a Pix key"
        raise BrasilInterfaceError(ErrorKind.INVALID_INPUT, _FN, msg, rule=rule)
    return PixKeyInfo(type=kind)
