# Copyright 2023-2026 Pietro Bondioli
"""CAEPF (caepf.R1 to caepf.R8)."""

from typing import Final, cast

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, caepf

FULLWIDTH: Final = (
    "\uff11\uff12\uff13\uff14\uff15\uff16\uff17\uff18\uff19"  # 123456789
    "\uff10\uff10\uff11\uff10\uff10"  # 00100
)


def test_is_valid_checks_the_shape_and_the_check_digits() -> None:
    """Fourteen digits after trim and separators, with both check digits right (R4 to R6)."""
    assert caepf.is_valid("12345678900100")
    assert caepf.is_valid(" 123.456.789/001-00 ")
    assert caepf.is_valid("111.444.777/001-54")
    assert caepf.is_valid("280.012.389/002-36")
    assert not caepf.is_valid("123.456.789/001-01")
    assert not caepf.is_valid("1234567890010")
    assert not caepf.is_valid("123_456_789_001_00")
    assert not caepf.is_valid(FULLWIDTH)


def test_is_valid_maps_remainder_ten_to_a_zero_check_digit() -> None:
    """When the first sum has remainder 10, the first check digit is 0 (R4)."""
    assert caepf.is_valid("00000700000015")
    assert not caepf.is_valid("00000700000016")


def test_is_valid_does_not_check_the_cpf_base() -> None:
    """Positions 1-9 are a CPF base, but the CPF check digits are not checked (R3)."""
    assert caepf.is_valid("123.456.789/999-78")


def test_is_valid_never_raises_for_a_value_that_is_not_text() -> None:
    """A non-string is not a value: the predicate answers false (C-NORM-1)."""
    assert not caepf.is_valid(cast("str", None))
    assert not caepf.is_valid(cast("str", 12345678900100))


def test_is_valid_is_false_over_the_length_cap() -> None:
    """A raw value over 256 code points is false, even with a valid CAEPF inside (C-NORM-8)."""
    assert not caepf.is_valid("12345678900100" + " " * 250)


def test_format_applies_the_mask() -> None:
    """Format returns ddd.ddd.ddd/ddd-dd for any accepted spelling (R7)."""
    assert caepf.format("12345678900100") == "123.456.789/001-00"
    assert caepf.format(" 123.456.789/001-00 ") == "123.456.789/001-00"
    assert caepf.format("123 456 789 001 00") == "123.456.789/001-00"


def test_format_does_not_check_the_check_digits() -> None:
    """Format shows a value with wrong check digits as it is (C-SIG-2)."""
    assert caepf.format("123.456.789/001-01") == "123.456.789/001-01"


def test_parse_returns_the_fourteen_digits() -> None:
    """Parse returns the canonical 14 digits (R8)."""
    assert caepf.parse("123.456.789/001-00") == "12345678900100"
    assert caepf.parse("12345678900101") == "12345678900101"


@pytest.mark.parametrize(
    ("value", "rule"),
    [
        ("", "caepf.R1"),
        ("123.456.789/001", "caepf.R1"),
        ("0" * 300, "caepf.R1"),
        ("1234567890010A", "caepf.R2"),
        ("12345678900100!", "caepf.R2"),
        (FULLWIDTH, "caepf.R2"),
        (cast("str", None), "caepf.R1"),
    ],
)
def test_format_raises_invalid_input_naming_the_rule_broken(value: str, rule: str) -> None:
    """A bad value raises invalid_input and names the rule it breaks (C-ERR-3)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        caepf.format(value)
    assert caught.value.kind == ErrorKind.INVALID_INPUT
    assert caught.value.function == "caepf.format"
    assert caught.value.rule == rule


@pytest.mark.parametrize(
    ("value", "rule"),
    [
        ("", "caepf.R1"),
        ("123456789001", "caepf.R1"),
        ("1234567890010A", "caepf.R2"),
        (cast("str", None), "caepf.R1"),
    ],
)
def test_parse_raises_invalid_input_naming_the_rule_broken(value: str, rule: str) -> None:
    """Parse raises invalid_input naming the rule the value breaks (C-ERR-3)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        caepf.parse(value)
    assert caught.value.kind == ErrorKind.INVALID_INPUT
    assert caught.value.function == "caepf.parse"
    assert caught.value.rule == rule
