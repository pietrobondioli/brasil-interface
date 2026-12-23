# Copyright 2023-2026 Pietro Bondioli
"""Text: the first letter in upper case, and no accents on Portuguese letters (text.R1 to R5)."""

import re
from typing import Final

from brasil_interface.errors import BrasilInterfaceError, ErrorKind

__all__ = ["capitalize", "remove_accents"]

_MAX_CODE_POINTS: Final = 256  # C-NORM-8, counted as given (DEC-271)
# C-NORM-10: the letters of the table and their upper case. Nothing else changes case, not even ß.
_UPPER: Final = str.maketrans(
    "abcdefghijklmnopqrstuvwxyzáàâãäçéêíóôõúü",
    "ABCDEFGHIJKLMNOPQRSTUVWXYZÁÀÂÃÄÇÉÊÍÓÔÕÚÜ",
)
# C-NORM-10: accents fold to the base letter, the same case. No Unicode normalisation (DEC-77).
_BASE: Final = str.maketrans(
    "áàâãäçéêíóôõúüÁÀÂÃÄÇÉÊÍÓÔÕÚÜ",
    "aaaaaceeiooouuAAAAACEEIOOOUU",
)


_SURROGATE: Final = re.compile(r"[\ud800-\udfff]")  # C-NORM-1: a lone surrogate is not text


def _text(fn: str, value: object) -> str:
    """Return the value, or raise invalid_input if it is not text or is over 256 code points."""
    if not isinstance(value, str) or len(value) > _MAX_CODE_POINTS:
        msg = f"{fn}: value is not text of 256 code points or fewer"
        raise BrasilInterfaceError(ErrorKind.INVALID_INPUT, fn, msg, rule="text.R5")
    if _SURROGATE.search(value):
        msg = f"{fn}: value has a lone surrogate"
        raise BrasilInterfaceError(ErrorKind.INVALID_INPUT, fn, msg, rule="text.R5")
    return value


def capitalize(value: str) -> str:
    """Return the value with its first letter in upper case, the rest unchanged (text.R1 to R5)."""
    s = _text("text.capitalize", value)
    return s[:1].translate(_UPPER) + s[1:]


def remove_accents(value: str) -> str:
    """Return the value with the accents of Portuguese letters removed (text.R1 to R5)."""
    return _text("text.removeAccents", value).translate(_BASE)
