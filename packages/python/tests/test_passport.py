# Copyright 2023-2026 Pietro Bondioli
"""Passport number (passport.R1 to R7)."""

from collections.abc import Callable
from typing import cast

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, passport


def test_generate_takes_two_letters_then_six_digits_from_the_draws(
    draws: Callable[[str], None],
) -> None:
    """Two letters A to Z, then six digits, in the order they are drawn (passport.R7)."""
    draws("QZ123456")
    assert passport.generate() == "QZ123456"


def test_generated_numbers_always_pass_is_valid() -> None:
    """Every generated number is a valid one (passport.R7, R6)."""
    assert all(passport.is_valid(passport.generate()) for _ in range(200))


def test_is_valid_gives_false_for_non_text_and_for_a_value_over_the_cap() -> None:
    """A non-string or an over-cap value is not a number, so it is false (C-NORM-1, C-NORM-8)."""
    assert not passport.is_valid(cast("str", 123456))
    assert not passport.is_valid("F" * 257)


def test_format_and_parse_give_the_canonical_form_after_trim_spaces_and_case() -> None:
    """Spaces go and letters go upper case; the value is 8 characters (passport.R5)."""
    assert passport.format(" fh 123456 ") == "FH123456"
    assert passport.parse("AB 123456") == "AB123456"


WRONG_SHAPE: list[tuple[Callable[[str], str], str, str]] = [
    (passport.format, "", "passport.R1"),
    (passport.parse, "FH12345", "passport.R1"),
    (passport.format, "FH-123456", "passport.R1"),
    (passport.parse, "ÉH123456", "passport.R2"),
    (passport.parse, "1H123456", "passport.R2"),
    (passport.parse, "F1234567", "passport.R2"),
    (passport.parse, "FH12345A", "passport.R1"),
    (passport.parse, "1H12345A", "passport.R1"),
    (passport.parse, "FH1234É", "passport.R1"),
    (passport.parse, "AB-123456", "passport.R1"),
    (passport.parse, "A-123456", "passport.R2"),
    (passport.parse, "F\n123456", "passport.R2"),
]


@pytest.mark.parametrize(("call", "value", "rule"), WRONG_SHAPE)
def test_wrong_shape_raises_invalid_input_naming_the_rule(
    call: Callable[[str], str],
    value: str,
    rule: str,
) -> None:
    """A wrong shape gives invalid_input and the rule of the first step it breaks (C-ERR-3)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        call(value)
    assert caught.value.kind == ErrorKind.INVALID_INPUT
    assert caught.value.rule == rule
