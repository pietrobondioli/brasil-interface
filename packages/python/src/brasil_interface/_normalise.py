# Copyright 2023-2026 Pietro Bondioli
"""Input normalisation shared by every domain (C-NORM-2 to C-NORM-8)."""

import re
import string
from dataclasses import dataclass
from typing import Final

from brasil_interface.errors import BrasilInterfaceError, ErrorKind

MAX_CODE_POINTS: Final = 256  # C-NORM-8

# Unicode White_Space (C-NORM-2), spelled out. Plain str.strip() also removes U+001C to U+001F.
WHITE_SPACE: Final = "".join(
    map(
        chr,
        [
            *range(0x09, 0x0E),
            0x20,
            0x85,
            0xA0,
            0x1680,
            *range(0x2000, 0x200B),
            0x2028,
            0x2029,
            0x202F,
            0x205F,
            0x3000,
        ],
    ),
)

_ASCII_UPPER: Final = str.maketrans(string.ascii_lowercase, string.ascii_uppercase)


@dataclass(frozen=True, slots=True)
class Shape:
    """What normalisation removes from one identifier, and the form it must match after that."""

    separators: str
    pattern: re.Pattern[str]
    upper: bool = False


def canonical(value: object, shape: Shape) -> str | None:
    """Return the canonical form of `value`, or None if it is not a string of that shape."""
    if not isinstance(value, str) or len(value) > MAX_CODE_POINTS:
        return None
    bare = "".join(c for c in value.strip(WHITE_SPACE) if c not in shape.separators)
    folded = bare.translate(_ASCII_UPPER) if shape.upper else bare
    return folded if shape.pattern.fullmatch(folded) else None


def canonical_or_raise(fn: str, value: object, shape: Shape) -> str:
    """Return `canonical`, or raise invalid_input naming `fn`."""
    s = canonical(value, shape)
    if s is None:
        raise BrasilInterfaceError(ErrorKind.INVALID_INPUT, fn, f"{fn}: value has the wrong shape")
    return s
