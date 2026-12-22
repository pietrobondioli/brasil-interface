# Copyright 2023-2026 Pietro Bondioli
"""RG: Registro Geral, the state identity number, by UF (rg.R1 to rg.R10).

Only SP, RJ and MG have a check digit. Every other UF is checked for shape only (DEC-56).
"""

import re
import secrets
from typing import Final

from brasil_interface._digits import DIGITS, char_value, mask, random_chars, weighted_sum
from brasil_interface._normalise import Shape, canonical
from brasil_interface._uf import UFS
from brasil_interface.errors import BrasilInterfaceError, ErrorKind, bad_argument

__all__ = [
    "format",
    "generate",
    "is_valid",
    "parse",
]

# rg.R1: `/` is not a separator in an RG value.
_SEPARATORS: Final = " .-"
_CHECKED: Final = ("SP", "RJ", "MG")  # the UFs with a check digit (rg.R3, R5, R7)
_UF_SHAPE: Final = Shape(
    separators="",
    pattern=re.compile("|".join(sorted(UFS))),
    rule="rg.R1",
    upper=True,
)
_SHAPES: Final = {
    "SP": Shape(
        separators=_SEPARATORS,
        pattern=re.compile(r"[0-9]{8}[0-9X]"),
        rule="rg.R2",
        upper=True,
    ),
    "RJ": Shape(
        separators=_SEPARATORS,
        pattern=re.compile(r"[0-9]{8}"),
        rule="rg.R4",
        upper=True,
    ),
    "MG": Shape(
        separators=_SEPARATORS,
        pattern=re.compile(r"M?[0-9]{8}"),
        rule="rg.R6",
        upper=True,
    ),
}
_OTHER: Final = Shape(
    separators=_SEPARATORS,
    pattern=re.compile(r"[A-Z0-9]+"),
    rule="rg.R8",
    upper=True,
)
_MASKS: Final = {"SP": "dd.ddd.ddd-d", "RJ": "d.ddd.ddd-d"}
_SP_W: Final = (2, 3, 4, 5, 6, 7, 8, 9)
# The SP check character, indexed by r = s mod 11 (rg.R3): 0 gives 0, 1 gives X, 2 gives 9, ...
_SP_CHECK: Final = "0X987654321"
_RJ_W: Final = (2, 1, 2, 1, 2, 1, 2)


def _flag(fn: str, field: str, rule: str, value: object) -> bool:
    """Return the option value, or raise invalid_argument unless it is a bool."""
    if isinstance(value, bool):
        return value
    raise bad_argument(fn, field, rule, f"{field} must be true or false")


def _uf_code(fn: str, value: object) -> str:
    """Return the canonical UF, or raise invalid_argument naming rg.R1."""
    code = canonical(value, _UF_SHAPE)
    if code is None:
        raise bad_argument(fn, "uf", "rg.R1", "uf is not one of the 27 codes")
    return code


def _shape(code: str) -> Shape:
    """Return the shape of the RG of UF `code` (rg.R2, R4, R6, R8)."""
    return _SHAPES.get(code, _OTHER)


def _canonical(code: str, value: object) -> str | None:
    """Return the canonical RG of `code`, with the M added for MG, or None on a wrong shape."""
    s = canonical(value, _shape(code))
    if s is None or code != "MG":
        return s
    return "M" + s.removeprefix("M")


def _require(fn: str, code: str, value: object) -> str:
    """Return the canonical RG, or raise invalid_input naming the rule of its UF."""
    s = _canonical(code, value)
    if s is None:
        msg = f"{fn}: value has the wrong shape for {code}"
        raise BrasilInterfaceError(ErrorKind.INVALID_INPUT, fn, msg, rule=_shape(code).rule)
    return s


def _shown(code: str, s: str) -> str:
    """Return the canonical RG with the mask of its UF. MG and other UFs have no mask."""
    pattern = _MASKS.get(code)
    return s if pattern is None else mask(pattern, s)


def _rj_digit(digits: str) -> int:
    """Return the check digit of seven digits (rg.R5): a product of ten or more adds its digits."""
    products = (char_value(c) * w for c, w in zip(digits, _RJ_W, strict=True))
    total = sum(p // 10 + p % 10 for p in products)
    return (10 - total % 10) % 10


def _check_ok(code: str, s: str) -> bool:
    """Return whether the check character of canonical `s` is right, for SP, RJ and MG."""
    if code == "SP":
        return _SP_CHECK[weighted_sum(s[:8], _SP_W) % 11] == s[8]
    body = s.removeprefix("M")
    return char_value(body[7]) == _rj_digit(body[:7])


def _random(code: str) -> str:
    """Return a canonical RG of `code` with a right check character. Test data only."""
    if code == "SP":
        body = random_chars(8, DIGITS)
        return body + _SP_CHECK[weighted_sum(body, _SP_W) % 11]
    body = random_chars(7, DIGITS)
    s = body + str(_rj_digit(body))
    return s if code == "RJ" else "M" + s


def is_valid(value: str, uf: str, *, check_digit: bool = True) -> bool:
    """Return whether `value` has the shape of an RG of `uf`, and for SP, RJ and MG its check digit.

    With `check_digit` true, a UF without a check digit rule is unsupported (rg.R9).
    """
    fn = "rg.isValid"
    check = _flag(fn, "checkDigit", "rg.R9", check_digit)
    code = _uf_code(fn, uf)
    if check and code not in _CHECKED:
        msg = f"{fn}: {code} has no check digit rule"
        raise BrasilInterfaceError(ErrorKind.UNSUPPORTED, fn, msg, rule="rg.R9")
    s = _canonical(code, value)
    return s is not None and (not check or _check_ok(code, s))


def format(value: str, uf: str) -> str:
    """Return the RG with the mask of its UF (rg.R2, R4), or the canonical form (rg.R6, R8)."""
    code = _uf_code("rg.format", uf)
    return _shown(code, _require("rg.format", code, value))


def parse(value: str, uf: str) -> str:
    """Return the canonical form of the RG of `uf` (rg.R2, R4, R6, R8)."""
    code = _uf_code("rg.parse", uf)
    return _require("rg.parse", code, value)


def generate(*, uf: str | None = None, formatted: bool = False) -> str:
    """Return a random RG of SP, RJ or MG with a right check digit (rg.R10). Test data only."""
    fn = "rg.generate"
    flag = _flag(fn, "formatted", "rg.R10", formatted)
    code = secrets.choice(_CHECKED) if uf is None else _uf_code(fn, uf)
    if code not in _CHECKED:
        msg = f"{fn}: {code} is not generated"
        raise BrasilInterfaceError(ErrorKind.UNSUPPORTED, fn, msg, rule="rg.R10")
    s = _random(code)
    return _shown(code, s) if flag else s
