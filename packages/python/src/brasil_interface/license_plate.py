# Copyright 2023-2026 Pietro Bondioli
"""Vehicle plate, Mercosul or old format, 7 characters (licensePlate.R1 to licensePlate.R13)."""

import re
import string
from dataclasses import dataclass
from typing import Final, Literal

from brasil_interface._digits import DIGITS, mask, random_chars
from brasil_interface._normalise import MAX_CODE_POINTS, Shape, canonical, trim
from brasil_interface._options import check_bool
from brasil_interface.errors import BrasilInterfaceError, ErrorKind, bad_argument

__all__ = [
    "LicensePlateFormat",
    "convert_to_mercosul",
    "format",
    "generate",
    "get_format",
    "is_valid",
    "parse",
]

type PlateFormat = Literal["mercosul", "legacy"]


@dataclass(frozen=True, slots=True)
class LicensePlateFormat:
    """Format of a valid plate: `mercosul` or `legacy` (licensePlate.R9)."""

    format: PlateFormat


_LENGTH: Final = 7
_MERCOSUL: Final = re.compile(r"[A-Z]{3}[0-9][A-Z][0-9]{2}")
_SHAPE: Final = Shape(
    separators="- ",
    pattern=re.compile(r"[A-Z]{3}[0-9][A-Z][0-9]{2}|[A-Z]{3}[0-9]{4}"),
    rule="licensePlate.R1",
    upper=True,
)
# One letter (L) or digit (N) per position: Mercosul LLLNLNN, old LLLNNNN (R4, R5).
_SLOTS: Final = {"mercosul": "LLLNLNN", "legacy": "LLLNNNN"}
_LEGACY_MASK: Final = "ddd-dddd"


def _kind(s: str) -> PlateFormat:
    """Return the format of a plate that already passed the shape (R4 or R5)."""
    return "mercosul" if _MERCOSUL.fullmatch(s) else "legacy"


def _rule(value: object) -> str:
    """Return the rule a bad value breaks: R2 mark, R3 non-ASCII, R1 length, else R4."""
    if not isinstance(value, str) or len(value) > MAX_CODE_POINTS:
        return "licensePlate.R1"
    bare = [c for c in trim(value) if c not in _SHAPE.separators]
    if any(not c.isalnum() for c in bare):
        return "licensePlate.R2"
    if any(not c.isascii() for c in bare):
        return "licensePlate.R3"
    return "licensePlate.R4" if len(bare) == _LENGTH else "licensePlate.R1"


def _canonical(fn: str, value: object) -> str:
    """Return the canonical plate, or raise invalid_input naming the rule the value breaks."""
    s = canonical(value, _SHAPE)
    if s is None:
        msg = f"{fn}: value has the wrong shape"
        raise BrasilInterfaceError(ErrorKind.INVALID_INPUT, fn, msg, rule=_rule(value))
    return s


def _plate_format(fn: str, value: object) -> PlateFormat:
    """Return the format of a generated plate, or raise invalid_argument (C-OPT-2)."""
    if value == "mercosul":
        return "mercosul"
    if value == "legacy":
        return "legacy"
    msg = 'plateFormat must be "mercosul" or "legacy"'
    raise bad_argument(fn, "plateFormat", "C-OPT-2", msg)


def is_valid(value: str) -> bool:
    """Return whether `value` is a valid plate in either format (licensePlate.R6)."""
    return canonical(value, _SHAPE) is not None


def format(value: str) -> str:
    """Return `AAA-1111` for the old format and `AAA1A11` for Mercosul (licensePlate.R8)."""
    s = _canonical("licensePlate.format", value)
    return s if _kind(s) == "mercosul" else mask(_LEGACY_MASK, s)


def parse(value: str) -> str:
    """Return the canonical 7-character uppercase form of a valid plate, no mask (R14)."""
    return _canonical("licensePlate.parse", value)


def get_format(value: str) -> LicensePlateFormat:
    """Return the format of a valid plate (licensePlate.R9)."""
    return LicensePlateFormat(format=_kind(_canonical("licensePlate.getFormat", value)))


def convert_to_mercosul(value: str) -> str:
    """Return the Mercosul form: the 2nd digit of an old plate becomes a letter (R10)."""
    s = _canonical("licensePlate.convertToMercosul", value)
    if _kind(s) == "mercosul":
        return s
    return s[:4] + string.ascii_uppercase[int(s[4])] + s[5:]


def generate(*, formatted: bool = False, plate_format: PlateFormat = "mercosul") -> str:
    """Return a random plate of the chosen format (licensePlate.R13). Test data only."""
    formatted = check_bool("licensePlate.generate", "formatted", formatted)
    kind = _plate_format("licensePlate.generate", plate_format)
    s = "".join(
        random_chars(1, string.ascii_uppercase if c == "L" else DIGITS) for c in _SLOTS[kind]
    )
    return mask(_LEGACY_MASK, s) if formatted and kind == "legacy" else s
