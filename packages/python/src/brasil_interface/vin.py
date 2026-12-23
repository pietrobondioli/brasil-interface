# Copyright 2023-2026 Pietro Bondioli
"""VIN: 17 characters, model year code, and in strict mode the check digit (vin.R1 to R9)."""

import re
from typing import Final

from brasil_interface._normalise import Shape, canonical
from brasil_interface._options import Mode, check_mode

__all__ = ["is_valid"]

_SHAPE: Final = Shape(
    separators=" ",
    pattern=re.compile(r"[A-HJ-NPR-Z0-9]{17}"),  # vin.R2: no I, O, Q
    rule="vin.R1",
    upper=True,
)
# vin.R4: 30 codes. U is not one, although the R-Y range would include it.
_YEAR_CODES: Final = frozenset("ABCDEFGHJKLMNPRSTVWXY123456789")
_WEIGHTS: Final = (8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2)  # vin.R7
_CHECK_CHARS: Final = "0123456789X"  # vin.R7: the remainder 10 gives X
# vin.R8: letter values as letter-value pairs, then the digits as their own value.
_LETTER_VALUES: Final = "A1B2C3D4E5F6G7H8J1K2L3M4N5P7R9S2T3U4V5W6X7Y8Z9"
_VALUE: Final = {
    **{c: int(v) for c, v in zip(_LETTER_VALUES[::2], _LETTER_VALUES[1::2], strict=True)},
    **{str(d): d for d in range(10)},
}


def _check_digit(s: str) -> str:
    """Return the position 9 digit for `s`: the weighted sum mod 11, `X` for 10 (vin.R7)."""
    return _CHECK_CHARS[sum(_VALUE[c] * w for c, w in zip(s, _WEIGHTS, strict=True)) % 11]


def is_valid(value: str, *, mode: Mode = "permissive") -> bool:
    """Return whether `value` is a valid VIN. `strict` also checks position 9 (vin.R5, R6)."""
    checked = check_mode("vin.isValid", mode)
    s = canonical(value, _SHAPE)
    if s is None or s[9] not in _YEAR_CODES:
        return False
    return checked == "permissive" or s[8] == _check_digit(s)
