# Copyright 2023-2026 Pietro Bondioli
"""CNS (cns.R1 to cns.R7)."""

from collections.abc import Callable
from typing import cast

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, cns

WIDE_DIGITS = (
    "\uff11\uff12\uff13\uff14\uff15\uff16\uff17\uff18\uff19\uff10\uff11\uff10\uff10\uff10\uff10"
)


def test_accepts_definitive_numbers_with_the_check_digit_right() -> None:
    """A definitive number passes when its check digit is right (R4 to R6)."""
    assert cns.is_valid("123456789010000")
    assert cns.is_valid("200055910360003")
    assert cns.is_valid("111111111110000")


def test_accepts_the_r5_case_where_the_remainder_is_one() -> None:
    """Remainder 1 needs 001 then the 8 check digit (R5)."""
    assert cns.is_valid("100000000060018")
    assert not cns.is_valid("100000000060010")


def test_accepts_provisional_numbers_whose_weighted_sum_is_a_multiple_of_11() -> None:
    """A provisional number starts with 7, 8 or 9 and its weighted sum is a multiple of 11 (R7)."""
    assert cns.is_valid("700000000000005")
    assert cns.is_valid("898001161218361")
    assert cns.is_valid("900012345678906")
    assert not cns.is_valid("700000000000006")


def test_rejects_a_wrong_check_digit_on_a_definitive_number() -> None:
    """A wrong check digit fails (R4)."""
    assert not cns.is_valid("123456789010001")
    assert not cns.is_valid("111111111111111")


def test_rejects_a_first_digit_with_no_type() -> None:
    """A first digit other than 1, 2, 7, 8 or 9 has no type (DEC-104)."""
    assert not cns.is_valid("000000000000000")
    assert not cns.is_valid("300000000000000")


def test_removes_spaces_and_trims_and_rejects_other_separators() -> None:
    """Spaces go; other separators and non-ASCII digits do not (C-NORM-3, C-NORM-4)."""
    assert cns.is_valid("123 456 789 010 000")
    assert cns.is_valid("  123456789010000\t")
    assert not cns.is_valid("123.456.789-010000")
    assert not cns.is_valid(WIDE_DIGITS)


def test_rejects_a_wrong_length_an_empty_string_and_a_value_over_the_cap() -> None:
    """Only 15 characters pass, and a value over 256 code points is false (C-NORM-7, C-NORM-8)."""
    assert not cns.is_valid("12345678901000")
    assert not cns.is_valid("1234567890100000")
    assert not cns.is_valid("")
    assert not cns.is_valid("1" * 257)


def test_is_valid_gives_false_for_a_value_that_is_not_a_string() -> None:
    """A non-string is not a value: the predicate answers false (C-NORM-1)."""
    assert not cns.is_valid(cast("str", 123_456_789_010_000))
    assert not cns.is_valid(cast("str", None))


def test_format_and_parse_give_the_15_canonical_digits_with_no_check() -> None:
    """Format and parse return the digits, with no mask and no check (DEC-105)."""
    assert cns.format("123 456 789 010 000") == "123456789010000"
    assert cns.format("123456789010001") == "123456789010001"
    assert cns.parse("  100000000060010  ") == "100000000060010"
    assert cns.parse("700000000000006") == "700000000000006"


WRONG_SHAPE: list[tuple[Callable[[object], str], object, str]] = [
    (lambda v: cns.format(cast("str", v)), "12345", "cns.R1"),
    (lambda v: cns.parse(cast("str", v)), "", "cns.R1"),
    (lambda v: cns.format(cast("str", v)), "123.456.789-010000", "cns.R2"),
    (lambda v: cns.parse(cast("str", v)), WIDE_DIGITS, "cns.R2"),
    (lambda v: cns.format(cast("str", v)), 123_456_789_010_000, "cns.R1"),
]


@pytest.mark.parametrize(("call", "value", "rule"), WRONG_SHAPE)
def test_wrong_shape_raises_invalid_input_naming_the_rule(
    call: Callable[[object], str],
    value: object,
    rule: str,
) -> None:
    """A wrong shape gives invalid_input and the rule of the first step it breaks (C-ERR-3)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        call(value)
    assert caught.value.kind == ErrorKind.INVALID_INPUT
    assert caught.value.rule == rule
