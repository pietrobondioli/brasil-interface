# Copyright 2023-2026 Pietro Bondioli
"""Check digits and masks shared by every domain."""

import secrets
import string
from collections.abc import Sequence
from typing import Final

DIGITS: Final = string.digits
MODULUS: Final = 11
ALNUM_UPPER: Final = string.digits + string.ascii_uppercase


def char_value(c: str) -> int:
    """Return the value of a character: its code point minus 48 (digits 0-9, A-Z 17-42, CNPJ R4)."""
    return ord(c) - 48


def weighted_sum(chars: str, weights: Sequence[int]) -> int:
    """Return the sum of character values times weights, left to right."""
    return sum(char_value(c) * w for c, w in zip(chars, weights, strict=True))


def mod11(total: int) -> int:
    """Return the check digit of a weighted sum: 0 for remainder 0 or 1, else 11 minus it."""
    r = total % MODULUS
    return 0 if r in (0, 1) else MODULUS - r


def all_same(s: str) -> bool:
    return len(set(s)) == 1


def random_chars(n: int, alphabet: str) -> str:
    """Return `n` characters, each uniform over `alphabet`."""
    return "".join(secrets.choice(alphabet) for _ in range(n))


def mask(pattern: str, chars: str) -> str:
    """Return `chars` written into `pattern`: each `d` takes the next character."""
    it = iter(chars)
    return "".join(next(it) if c == "d" else c for c in pattern)


def key_weights(n: int) -> list[int]:
    """Return weights 2 to 9 cycling from the right, the last character weighing 2 (R5, R8)."""
    return [(n - 1 - i) % 8 + 2 for i in range(n)]


def key_check_digit(body: str) -> str:
    """Return the check digit of a key body: mod 11 of the weighted sum (NF-e R5, NFS-e R8)."""
    return str(mod11(weighted_sum(body, key_weights(len(body)))))
