# Copyright 2023-2026 Pietro Bondioli
"""CEI (cei.R1 to cei.R5)."""

from typing import cast

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, cei


def test_is_valid_checks_the_shape_and_the_check_digit() -> None:
    """Twelve digits after trim and separators, with the check digit right (R3)."""
    assert cei.is_valid("212345678916")
    assert cei.is_valid("21.234.56789/16")
    assert cei.is_valid(" 21 234 567 891 6 ")
    assert cei.is_valid("110000000014")
    assert cei.is_valid("512345678907")
    assert not cei.is_valid("212345678917")
    assert not cei.is_valid("21234567891")
    assert not cei.is_valid("2123456789160")
    assert not cei.is_valid("2123456789A6")


def test_is_valid_takes_a_zero_check_digit_when_the_tens_and_units_sum_to_ten() -> None:
    """When the sum of the tens and units digits is a multiple of 10, the check digit is 0 (R3)."""
    assert cei.is_valid("100000000030")
    assert not cei.is_valid("100000000031")


def test_is_valid_never_raises_for_a_value_that_is_not_text() -> None:
    """A non-string is not a value: the predicate answers false (C-NORM-1)."""
    assert not cei.is_valid(cast("str", None))
    assert not cei.is_valid(cast("str", 212345678916))


def test_is_valid_is_false_over_the_length_cap() -> None:
    """A raw value over 256 code points is false, even with a valid CEI inside (C-NORM-8)."""
    assert not cei.is_valid("212345678916" + " " * 250)


def test_format_applies_the_mask() -> None:
    """Format returns dd.ddd.ddddd/dd for any accepted spelling (R4)."""
    assert cei.format("212345678916") == "21.234.56789/16"
    assert cei.format(" 21 234 567 891 6 ") == "21.234.56789/16"


def test_format_does_not_check_the_check_digit() -> None:
    """Format shows a value with a wrong check digit as it is (C-SIG-2)."""
    assert cei.format("212345678917") == "21.234.56789/17"


def test_parse_returns_the_twelve_digits() -> None:
    """Parse returns the canonical 12 digits (R5)."""
    assert cei.parse("21.234.56789/16") == "212345678916"
    assert cei.parse("212345678917") == "212345678917"


@pytest.mark.parametrize(
    ("value", "rule"),
    [
        ("", "cei.R1"),
        ("21234567891", "cei.R1"),
        ("0" * 300, "cei.R1"),
        ("2123456789A6", "cei.R2"),
        ("21234567891!", "cei.R2"),
        (cast("str", None), "cei.R1"),
    ],
)
def test_format_raises_invalid_input_naming_the_rule_broken(value: str, rule: str) -> None:
    """A bad value raises invalid_input and names the rule it breaks (C-ERR-3)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        cei.format(value)
    assert caught.value.kind == ErrorKind.INVALID_INPUT
    assert caught.value.function == "cei.format"
    assert caught.value.rule == rule


@pytest.mark.parametrize(
    ("value", "rule"),
    [
        ("", "cei.R1"),
        ("2123456789160", "cei.R1"),
        ("2123456789A6", "cei.R2"),
        (cast("str", None), "cei.R1"),
    ],
)
def test_parse_raises_invalid_input_naming_the_rule_broken(value: str, rule: str) -> None:
    """Parse raises invalid_input naming the rule the value breaks (C-ERR-3)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        cei.parse(value)
    assert caught.value.kind == ErrorKind.INVALID_INPUT
    assert caught.value.function == "cei.parse"
    assert caught.value.rule == rule
