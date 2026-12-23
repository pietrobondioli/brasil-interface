# Copyright 2023-2026 Pietro Bondioli
"""CBO 2002: an occupation code of the MTE list, six digits or NNNN-NN (cbo.R1 to cbo.R6)."""

from dataclasses import dataclass
from typing import Final

from brasil_interface._data_cbo_cbo import CBO_CBO
from brasil_interface._normalise import bounded
from brasil_interface.errors import BrasilInterfaceError, ErrorKind

__all__ = [
    "CboInfo",
    "format",
    "get",
    "is_valid",
    "parse",
]

_HYPHEN_AT: Final = 4  # the printed form NNNN-NN has its hyphen here (cbo.R2, DEC-122)
_CODE_LENGTH: Final = 6
_DIGITS: Final = "0123456789"


@dataclass(frozen=True, slots=True)
class CboInfo:
    """One occupation of the CBO 2002 list, as `get` returns it. `title` is as the MTE prints it."""

    code: str
    title: str


def _digits(value: object) -> tuple[str | None, str]:
    """Return the six digits of `value`, or None and the rule it breaks (cbo.R6 order).

    The cap and the type give R1 first (C-NORM-8). A symbol is R2: the hyphen counts
    only at index 4. Then a letter, a digit outside ASCII or a wrong length is R1.
    The ASCII space is a separator anywhere (C-NORM-3).
    """
    text = bounded(value)
    if text is None:
        return None, "cbo.R1"
    chars = list(text.replace(" ", ""))
    if any(
        (c == "-" and i != _HYPHEN_AT) or (c != "-" and not c.isalnum())
        for i, c in enumerate(chars)
    ):
        return None, "cbo.R2"
    bare = "".join(c for c in chars if c != "-")
    if len(bare) != _CODE_LENGTH or any(c not in _DIGITS for c in bare):
        return None, "cbo.R1"
    return bare, ""


def _required(fn: str, value: object) -> str:
    """Return the six digits, or raise invalid_input naming `fn` and the rule the value breaks."""
    s, rule = _digits(value)
    if s is None:
        raise BrasilInterfaceError(
            ErrorKind.INVALID_INPUT,
            fn,
            f"{fn}: value has the wrong shape",
            rule=rule,
        )
    return s


def is_valid(value: str) -> bool:
    """Return whether `value` is one of the 2,694 codes of the CBO 2002 list (cbo.R1 to R3).

    Never raises for the value.
    """
    s, _ = _digits(value)
    return s is not None and any(row.code == s for row in CBO_CBO)


def format(value: str) -> str:
    """Return the printed form `NNNN-NN`. No list check. Raises invalid_input."""
    s = _required("cbo.format", value)
    return f"{s[:_HYPHEN_AT]}-{s[_HYPHEN_AT:]}"


def parse(value: str) -> str:
    """Return the six digits, with no hyphen. No list check. Raises invalid_input."""
    return _required("cbo.parse", value)


def get(value: str) -> CboInfo | None:
    """Return the record of a code in the list, or None if absent or malformed (C-NULL-1)."""
    s, _ = _digits(value)
    if s is None:
        return None
    for row in CBO_CBO:
        if row.code == s:
            return CboInfo(row.code, row.title)
    return None
