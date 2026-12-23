# Copyright 2023-2026 Pietro Bondioli
"""Credit card number (PAN): 12 to 19 digits with a Luhn check digit (creditCard.R1 to R7)."""

import re
from typing import Final

from brasil_interface._normalise import Shape, canonical

__all__ = ["is_valid"]

_SHAPE: Final = Shape(
    separators=" ",
    pattern=re.compile(r"[0-9]{12,19}"),
    rule="creditCard.R1",
)


def _luhn_ok(s: str) -> bool:
    """Return whether the Luhn sum is divisible by 10 (creditCard.R3, R4)."""
    total = 0
    for i, c in enumerate(reversed(s)):
        d = int(c) * 2 if i % 2 else int(c)
        total += sum(divmod(d, 10))  # for d above 9 this is d - 9 (creditCard.R4)
    return total % 10 == 0


def is_valid(value: str) -> bool:
    """Return whether `value` is 12 to 19 digits with a valid Luhn digit (R7, never raises)."""
    s = canonical(value, _SHAPE)
    return s is not None and _luhn_ok(s)
