# Copyright 2023-2026 Pietro Bondioli
"""Phone: Brazilian phone number, fixed or mobile (phone.R1 to phone.R12)."""

import re
import secrets
from typing import Final

from brasil_interface._data import PHONE_AREA_CODES
from brasil_interface._digits import DIGITS, mask, random_chars
from brasil_interface._normalise import Shape, bounded, canonical, trim
from brasil_interface._options import check_bool
from brasil_interface.errors import BrasilInterfaceError, ErrorKind

__all__ = [
    "format",
    "generate",
    "is_valid",
    "is_valid_landline",
    "is_valid_mobile",
    "is_valid_service",
    "parse",
    "remove_international_dialing_code",
]

# Separators are ( ) - and space (C-NORM-3). `+` is never a separator (phone.R2).
_SHAPE: Final = Shape(separators="()- ", pattern=re.compile(r"[0-9]{10,11}"), rule="phone.R1")
_DDDS: Final = tuple(PHONE_AREA_CODES)
_FIXED_LEN: Final = 10  # DDD and 8 digits
_MOBILE_LEN: Final = 11  # DDD and 9 digits
_MASK_FIXED: Final = "dd dddd-dddd"  # R10
_MASK_MOBILE: Final = "dd ddddd-dddd"  # R10
_SERVICE: Final = re.compile(r"(?:300|303|500|800|900)[0-9]{7}")  # R15


def _invalid(fn: str, message: str, rule: str) -> BrasilInterfaceError:
    """Return the invalid_input error for a value that fails a phone rule."""
    return BrasilInterfaceError(ErrorKind.INVALID_INPUT, fn, f"{fn}: {message}", rule=rule)


def _subscriber_ok(s: str) -> bool:
    """Mobile subscriber: 9 digits starting 7 to 9 (R4). Fixed: 8 digits starting 2 to 6 (R5)."""
    return s[2] in "789" if len(s) == _MOBILE_LEN else s[2] in "23456"


def _shape(fn: str, value: object) -> str:
    """Return the canonical form, or invalid_input: R2 for a plus sign, R1 for any other shape."""
    s = canonical(value, _SHAPE)
    if s is None:
        b = bounded(value)
        rule = "phone.R2" if b is not None and "+" in b else "phone.R1"
        raise _invalid(fn, "value has the wrong shape", rule)
    return s


def _checked(fn: str, value: object) -> str:
    """Return the canonical form after the shape (R1, R2) and subscriber (R4, R5) checks."""
    s = _shape(fn, value)
    if not _subscriber_ok(s):
        rule = "phone.R4" if len(s) == _MOBILE_LEN else "phone.R5"
        raise _invalid(fn, "subscriber shape is wrong", rule)
    return s


def _valid_digits(value: object) -> str | None:
    """Return the canonical form if the DDD and the subscriber are valid, else None."""
    s = canonical(value, _SHAPE)
    return s if s is not None and s[:2] in PHONE_AREA_CODES and _subscriber_ok(s) else None


def is_valid(value: str) -> bool:
    """Return whether `value` is a phone number: a table DDD and a valid subscriber (R1 to R6)."""
    return _valid_digits(value) is not None


def is_valid_landline(value: str) -> bool:
    """Return whether `value` is a valid fixed number: `is_valid` with 10 digits (R13)."""
    s = _valid_digits(value)
    return s is not None and len(s) == _FIXED_LEN


def is_valid_mobile(value: str) -> bool:
    """Return whether `value` is a valid mobile number: `is_valid` with 11 digits (R14)."""
    s = _valid_digits(value)
    return s is not None and len(s) == _MOBILE_LEN


def is_valid_service(value: str) -> bool:
    """Return whether `value` is a CNG service number: 10 digits, series 300 to 900 (R15, R16)."""
    s = canonical(value, _SHAPE)
    return s is not None and _SERVICE.fullmatch(s) is not None


def format(value: str) -> str:
    """Return `DD NNNN-NNNN` (fixed) or `DD NNNNN-NNNN` (mobile). The DDD is not checked (R10)."""
    s = _checked("phone.format", value)
    return mask(_MASK_MOBILE if len(s) == _MOBILE_LEN else _MASK_FIXED, s)


def parse(value: str) -> str:
    """Return the canonical digits of a value that passes the checks of `format` (R11)."""
    return _checked("phone.parse", value)


def remove_international_dialing_code(value: str) -> str:
    """Return the value without a leading `+55` and the blanks after it (R9)."""
    fn = "phone.removeInternationalDialingCode"
    t = bounded(value)
    if not t:
        raise _invalid(fn, "value is empty", "phone.R9")
    if not t.startswith("+55"):
        return t
    rest = trim(t[3:])
    if not rest:
        raise _invalid(fn, "nothing after +55", "phone.R9")
    return rest


def generate(*, formatted: bool = False) -> str:
    """Return a random mobile phone number that passes `is_valid`. Test data only."""
    formatted = check_bool("phone.generate", "formatted", formatted)
    s = f"{secrets.choice(_DDDS)}9{random_chars(_MOBILE_LEN - 3, DIGITS)}"
    return mask(_MASK_MOBILE, s) if formatted else s
