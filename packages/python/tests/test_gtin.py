# Copyright 2023-2026 Pietro Bondioli
"""GTIN (gtin.R1 to gtin.R5)."""

from collections.abc import Callable
from typing import cast

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, gtin

WIDE_DIGITS = "\uff14\uff10\uff10\uff16\uff13\uff18\uff11\uff13\uff13\uff13\uff13\uff19\uff13\uff11"


def test_accepts_gtin_8_12_13_and_14_with_the_check_digit_right() -> None:
    """Each length passes when its check digit is right (R1 to R3)."""
    assert gtin.is_valid("73513537")
    assert gtin.is_valid("036000291452")
    assert gtin.is_valid("6291041500213")
    assert gtin.is_valid("10614141000415")
    assert gtin.is_valid("4006381333931")
    assert gtin.is_valid("04006381333931")


def test_rejects_a_wrong_check_digit() -> None:
    """A check digit that does not match the data fails (R3)."""
    assert not gtin.is_valid("6291041500214")
    assert not gtin.is_valid("73513538")
    assert not gtin.is_valid("6291041500210")


def test_gives_check_digit_zero_when_the_weighted_sum_is_a_multiple_of_ten() -> None:
    """The check is (10 - S mod 10) mod 10, so a zero sum gives 0, not 10 (R3)."""
    assert gtin.is_valid("50000050")
    assert gtin.is_valid("00000000")
    assert not gtin.is_valid("50000058")
    assert gtin.get_info("50000050").check_digit == "0"


def test_accepts_only_lengths_8_12_13_and_14() -> None:
    """Any other length is false (R1)."""
    assert not gtin.is_valid("1234567")
    assert not gtin.is_valid("123456789")
    assert not gtin.is_valid("1234567890")
    assert not gtin.is_valid("36000291452")
    assert not gtin.is_valid("123456789012345")


def test_removes_spaces_and_trims_and_rejects_other_separators() -> None:
    """Spaces go; hyphens, dots and non-ASCII digits do not (C-NORM-3, C-NORM-4)."""
    assert gtin.is_valid("4 006 381 333 931")
    assert gtin.is_valid("  4006381333931\t")
    assert not gtin.is_valid("4006-381-333931")
    assert not gtin.is_valid("4006.381.333931")
    assert not gtin.is_valid(WIDE_DIGITS)


def test_rejects_an_empty_string_and_a_value_over_the_cap() -> None:
    """Blank and empty values are false, and so is one over 256 code points (C-NORM-7, C-NORM-8)."""
    assert not gtin.is_valid("")
    assert not gtin.is_valid("   ")
    assert not gtin.is_valid("0" * 257)


def test_is_valid_gives_false_for_a_value_that_is_not_a_string() -> None:
    """A non-string is not a value: the predicate answers false (C-NORM-1)."""
    assert not gtin.is_valid(cast("str", 4_006_381_333_931))
    assert not gtin.is_valid(cast("str", None))


def test_get_info_gives_the_type_from_the_length_the_digits_and_the_check_digit() -> None:
    """The type is GTIN-8, 12, 13 or 14 by length; value is canonical; check digit is text (R5)."""
    assert gtin.get_info("73513537") == gtin.GtinInfo(
        type="GTIN-8",
        value="73513537",
        check_digit="7",
    )
    assert gtin.get_info("036000291452") == gtin.GtinInfo(
        type="GTIN-12",
        value="036000291452",
        check_digit="2",
    )
    assert gtin.get_info("6291041500213") == gtin.GtinInfo(
        type="GTIN-13",
        value="6291041500213",
        check_digit="3",
    )
    assert gtin.get_info("04006381333931") == gtin.GtinInfo(
        type="GTIN-14",
        value="04006381333931",
        check_digit="1",
    )
    assert gtin.get_info("4 006 381 333 931") == gtin.GtinInfo(
        type="GTIN-13",
        value="4006381333931",
        check_digit="1",
    )


WRONG_CALLS: list[tuple[Callable[[object], object], object, ErrorKind, str]] = [
    (lambda v: gtin.get_info(cast("str", v)), "1234567", ErrorKind.INVALID_INPUT, "gtin.R1"),
    (lambda v: gtin.get_info(cast("str", v)), "", ErrorKind.INVALID_INPUT, "gtin.R1"),
    (lambda v: gtin.get_info(cast("str", v)), WIDE_DIGITS, ErrorKind.INVALID_INPUT, "gtin.R1"),
    (
        lambda v: gtin.get_info(cast("str", v)),
        "6291041500214",
        ErrorKind.INVALID_CHECK_DIGIT,
        "gtin.R3",
    ),
]


@pytest.mark.parametrize(("call", "value", "kind", "rule"), WRONG_CALLS)
def test_get_info_raises_the_kind_and_the_rule_for_a_wrong_length_or_digit(
    call: Callable[[object], object],
    value: object,
    kind: ErrorKind,
    rule: str,
) -> None:
    """A wrong length is invalid_input (R1); a wrong check digit is invalid_check_digit (R3)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        call(value)
    assert caught.value.kind == kind
    assert caught.value.rule == rule
