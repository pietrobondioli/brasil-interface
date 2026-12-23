# Copyright 2023-2026 Pietro Bondioli
"""State registration, Sao Paulo only (ie.R1 to ie.R9). The other 26 UFs are on hold."""

import re
from typing import Final

from brasil_interface._digits import DIGITS, char_value, mask, random_chars, weighted_sum
from brasil_interface._normalise import Shape, canonical, canonical_or_raise
from brasil_interface._options import Mode, check_bool, check_mode
from brasil_interface._uf import uf_of
from brasil_interface.errors import BrasilInterfaceError, ErrorKind

__all__ = [
    "format",
    "generate",
    "is_valid",
    "parse",
]

# ie.R2: 12 digits (commercial), or P and 12 digits (rural producer).
_SHAPE: Final = Shape(
    separators=".-/ ",
    pattern=re.compile(r"P?[0-9]{12}"),
    rule="ie.R2",
    upper=True,
)
_LENGTH: Final = 12  # digits in the commercial form
_COMMERCIAL_MASK: Final = "ddd.ddd.ddd.ddd"
_RURAL_MASK: Final = "d-dddddddd.d/ddd"  # the P is written as d: each d takes the next character
_W1: Final = (1, 3, 4, 5, 6, 7, 8, 10)
_W2: Final = (3, 2, 10, 9, 8, 7, 6, 5, 4, 3, 2)


def _require_sp(fn: str, uf: str) -> None:
    """Raise unless the UF is SP, the only one with written rules (ie.R1). Runs before the value."""
    if uf_of(fn, uf) != "SP":
        raise BrasilInterfaceError(
            ErrorKind.UNSUPPORTED,
            fn,
            f"{fn}: only SP has rules",
            rule="ie.R1",
        )


def _digit(chars: str, weights: tuple[int, ...]) -> int:
    """Return the last digit of the sum mod 11, so remainder 10 gives 0 (ie.R3 to R5)."""
    return (weighted_sum(chars, weights) % 11) % 10


def _check_digits_ok(s: str) -> bool:
    if len(s) == _LENGTH:
        return _digit(s[:8], _W1) == char_value(s[8]) and _digit(s[:11], _W2) == char_value(s[11])
    return _digit(s[1:9], _W1) == char_value(s[9])


def is_valid(value: str, uf: str, *, mode: Mode = "permissive") -> bool:
    """Return whether `value` is a valid SP registration. `mode` changes nothing (ie.R8)."""
    check_mode("ie.isValid", mode)
    _require_sp("ie.isValid", uf)
    s = canonical(value, _SHAPE)
    return s is not None and _check_digits_ok(s)


def format(value: str, uf: str) -> str:
    """Return the SP mask of the registration (ie.R7)."""
    _require_sp("ie.format", uf)
    s = canonical_or_raise("ie.format", value, _SHAPE)
    return mask(_COMMERCIAL_MASK if len(s) == _LENGTH else _RURAL_MASK, s)


def parse(value: str, uf: str) -> str:
    """Return the canonical form: 12 digits, or P and 12 digits (ie.R6)."""
    _require_sp("ie.parse", uf)
    return canonical_or_raise("ie.parse", value, _SHAPE)


def generate(*, uf: str | None = None, formatted: bool = False) -> str:
    """Return a random SP registration, commercial form (ie.R10). Test data only.

    Without uf a supported UF is drawn (SP today). The options are checked before the UF.
    """
    fn = "ie.generate"
    formatted = check_bool(fn, "formatted", formatted)
    if uf is not None:
        _require_sp(fn, uf)
    head = random_chars(8, DIGITS)
    s = f"{head}{_digit(head, _W1)}{random_chars(2, DIGITS)}"
    full = f"{s}{_digit(s, _W2)}"
    return mask(_COMMERCIAL_MASK, full) if formatted else full
