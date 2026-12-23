# Copyright 2023-2026 Pietro Bondioli
"""CNM, the Código Nacional de Matrícula of a property, 16 digits (certidao.R1 to certidao.R9)."""

import re
from dataclasses import dataclass
from typing import Final

from brasil_interface._digits import char_value, mask
from brasil_interface._normalise import Shape, Steps, bounded, canonical_or_raise
from brasil_interface.errors import BrasilInterfaceError, ErrorKind

__all__ = [
    "CertidaoInfo",
    "format",
    "get_info",
    "parse",
]


@dataclass(frozen=True, slots=True)
class CertidaoInfo:
    """The four fields of a valid CNM (certidao.R8)."""

    cns: str
    book: str
    number: str
    check_digits: str


_MASK: Final = "dddddd.d.ddddddd-dd"
_SHAPE: Final = Shape(
    separators="",
    pattern=re.compile(r"[0-9]{16}"),
    rule="certidao.R1",
    steps=Steps(
        symbol="certidao.R2",
        alphabet="certidao.R1",
        length="certidao.R1",
        chars=re.compile(r"[0-9]"),
        size=16,
    ),
)


def _unmask(value: object) -> object:
    """Return the 16 digits when the value is exactly the mask (certidao.R2), else the value."""
    text = bounded(value)
    if text is None or len(text) != len(_MASK):
        return value
    if any(m not in (c, "d") for c, m in zip(text, _MASK, strict=True)):
        return value
    return "".join(c for c, m in zip(text, _MASK, strict=True) if m == "d")


def _cnm(fn: str, value: object) -> str:
    """Return the 16 digits, or raise invalid_input naming the rule broken (R1, R2, R3)."""
    s = canonical_or_raise(fn, _unmask(value), _SHAPE)
    if s[6] not in ("2", "3"):
        msg = f"{fn}: the book is not 2 or 3"
        raise BrasilInterfaceError(ErrorKind.INVALID_INPUT, fn, msg, rule="certidao.R3")
    return s


def _check_digits(n14: str) -> str:
    """Return DD, the check digits of the 14-digit number N (certidao.R4)."""
    r = 0
    for c in n14:
        r = (r * 10 + char_value(c)) % 97
    return f"{98 - ((3 * r) % 97):02d}"


def format(value: str) -> str:
    """Return the mask `CCCCCC.L.NNNNNNN-DD` (certidao.R6). Does not check the check digits."""
    return mask(_MASK, _cnm("certidao.format", value))


def parse(value: str) -> str:
    """Return the 16 digits without the mask (certidao.R7). Does not check the check digits."""
    return _cnm("certidao.parse", value)


def get_info(value: str) -> CertidaoInfo:
    """Return the four fields of a valid CNM (certidao.R8). A wrong DD is invalid_check_digit."""
    s = _cnm("certidao.getInfo", value)
    if _check_digits(s[:14]) != s[14:]:
        msg = "certidao.getInfo: wrong check digits"
        raise BrasilInterfaceError(
            ErrorKind.INVALID_CHECK_DIGIT,
            "certidao.getInfo",
            msg,
            rule="certidao.R4",
        )
    return CertidaoInfo(cns=s[:6], book=s[6], number=s[7:14], check_digits=s[14:])
