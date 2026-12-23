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
_ASCII_LOWER: Final = str.maketrans(string.ascii_uppercase, string.ascii_lowercase)
# Accented letters that fold to their base letter (C-NORM-10), upper case included.
_ACCENTS: Final = {
    "a": "áàâãäÁÀÂÃÄ",
    "c": "çÇ",
    "e": "éêÉÊ",
    "i": "íÍ",
    "o": "óôõÓÔÕ",
    "u": "úüÚÜ",
}
_BASE: Final = {c: base for base, letters in _ACCENTS.items() for c in letters}


@dataclass(frozen=True, slots=True)
class Steps:
    """The rules of the three normalisation steps a wrong shape can break, checked in this order."""

    symbol: str  # C-NORM-3: neither an ASCII letter nor an ASCII digit
    alphabet: str  # C-NORM-4: an ASCII letter or digit outside `chars`
    length: str  # C-NORM-7, C-NORM-1, C-NORM-8: length, not text, or over the cap
    chars: re.Pattern[str]  # one allowed character, tested once per character
    size: int | None = None  # the canonical length, when a value that has it breaks `Shape.rule`


@dataclass(frozen=True, slots=True)
class Shape:
    """What normalisation removes from one identifier, and the form it must match after that."""

    separators: str
    pattern: re.Pattern[str]
    rule: str
    upper: bool = False
    steps: Steps | None = (
        None  # which rule each step breaks; without it every wrong shape gives `rule`
    )


_RUNS: Final = re.compile(f"[{re.escape(WHITE_SPACE)}]+")


def trim(value: str) -> str:
    """Return `value` without the C-NORM-2 spaces at its ends."""
    return value.strip(WHITE_SPACE)


def collapse(value: str) -> str:
    """Return `value` trimmed, with each run of C-NORM-2 spaces as one U+0020."""
    return _RUNS.sub(" ", trim(value))


def fold_name(name: str) -> str:
    """Return the form names are compared in: single spaces, no accents, lower case (C-NORM-10)."""
    return "".join(_BASE.get(c, c) for c in collapse(name).translate(_ASCII_LOWER))


def bounded(value: object) -> str | None:
    """Return `value` trimmed, or None if it is not a string or is over the cap (C-NORM-8)."""
    if not isinstance(value, str) or len(value) > MAX_CODE_POINTS:
        return None
    return trim(value)


def folded(value: object, shape: Shape) -> str | None:
    """Return the trimmed value, separators gone, a-z folded; None if not text or too long."""
    trimmed = bounded(value)
    if trimmed is None:
        return None
    bare = "".join(c for c in trimmed if c not in shape.separators)
    return bare.translate(_ASCII_UPPER) if shape.upper else bare


def canonical(value: object, shape: Shape) -> str | None:
    """Return the canonical form of `value`, or None if it is not a string of that shape."""
    s = folded(value, shape)
    return s if s is not None and shape.pattern.fullmatch(s) else None


def _broken_rule(s: str | None, shape: Shape) -> str:
    """Return the first step of `shape.steps` that `s` breaks, else `shape.rule`."""
    steps = shape.steps
    if steps is None:
        return shape.rule
    if s is None:
        return steps.length
    if any(not (c.isascii() and c.isalnum()) for c in s):
        return steps.symbol
    if any(steps.chars.fullmatch(c) is None for c in s):
        return steps.alphabet
    return shape.rule if len(s) == steps.size else steps.length


def canonical_or_raise(fn: str, value: object, shape: Shape) -> str:
    """Return `canonical`, or raise invalid_input naming `fn` and the rule the value breaks."""
    s = canonical(value, shape)
    if s is None:
        raise BrasilInterfaceError(
            ErrorKind.INVALID_INPUT,
            fn,
            f"{fn}: value has the wrong shape",
            rule=_broken_rule(folded(value, shape), shape),
        )
    return s
