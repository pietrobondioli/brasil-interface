# Copyright 2023-2026 Pietro Bondioli
"""PIS: social integration number of a worker (pis.R1 to pis.R9)."""

import re
from typing import Final

from brasil_interface._digits import DIGITS, char_value, mask, mod11, random_chars, weighted_sum
from brasil_interface._normalise import Shape, canonical, canonical_or_raise
from brasil_interface._options import check_bool

SHAPE: Final = Shape(separators=" .-", pattern=re.compile(r"[0-9]{11}"))
MASK: Final = "ddd.ddddd.dd-d"
W: Final = (3, 2, 9, 8, 7, 6, 5, 4, 3, 2)


def _valid(s: str) -> bool:
    """Check digit matches (R3 to R5), and the value is not 00000000000 (R6)."""
    return s != "00000000000" and mod11(weighted_sum(s[:10], W)) == char_value(s[10])


def is_valid(value: str) -> bool:
    """Return whether `value` is a valid PIS."""
    s = canonical(value, SHAPE)
    return s is not None and _valid(s)


def format(value: str) -> str:  # noqa: A001
    """Return the mask `ddd.ddddd.dd-d`."""
    return mask(MASK, canonical_or_raise("pis.format", value, SHAPE))


def parse(value: str) -> str:
    """Return the 11-digit canonical form."""
    return canonical_or_raise("pis.parse", value, SHAPE)


def generate(*, formatted: bool = False) -> str:
    """Return a random valid PIS. Test data only."""
    formatted = check_bool("pis.generate", "formatted", formatted)
    while True:
        base = random_chars(10, DIGITS)
        s = f"{base}{mod11(weighted_sum(base, W))}"
        if _valid(s):
            return mask(MASK, s) if formatted else s
