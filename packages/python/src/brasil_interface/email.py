# Copyright 2023-2026 Pietro Bondioli
"""E-mail address, by the WHATWG syntax of `<input type="email">` (email.R1 to email.R12)."""

import re
from typing import Final

from brasil_interface._normalise import bounded

__all__ = ["is_valid"]

_LABEL: Final = r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?"
_EMAIL: Final = re.compile(
    r"[a-zA-Z0-9.!#$%&'*+/=?^_`{|}~-]+@" + _LABEL + r"(?:\." + _LABEL + r")*",
)


def is_valid(value: str) -> bool:
    """Return whether `value` is an e-mail address by the WHATWG syntax (email.R3 to email.R9)."""
    s = bounded(value)
    return s is not None and _EMAIL.fullmatch(s) is not None
