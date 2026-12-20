# Copyright 2023-2026 Pietro Bondioli
"""RENAVAM (renavam.R1 to R8)."""

from brasil_interface import renavam

RENAVAM_LENGTH = 11


def test_eleven_digit_value() -> None:
    """A valid 11-digit RENAVAM passes."""
    assert renavam.is_valid("00639884962")
    assert not renavam.is_valid("00639884963")


def test_nine_digits_are_padded_with_two_zeros() -> None:
    """9 digits are a historical code: `00` is added on the left (R3)."""
    assert renavam.is_valid("639884962")


def test_other_lengths_are_invalid() -> None:
    """10 digits are invalid: no other padding exists (R4)."""
    assert not renavam.is_valid("6398849626")


def test_generate_is_valid() -> None:
    """Generated values are 11 digits and pass isValid."""
    for _ in range(50):
        value = renavam.generate()
        assert len(value) == RENAVAM_LENGTH
        assert renavam.is_valid(value)
