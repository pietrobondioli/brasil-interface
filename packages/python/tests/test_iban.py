# Copyright 2023-2026 Pietro Bondioli
"""IBAN (iban.R1 to iban.R7)."""

from collections.abc import Callable
from typing import cast

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, iban

VALID = "BR1800360305000010009795493C1"
HOLDER_ZERO = "BR4500360305000010009795493C0"
TYPE_ONE = "BR450036030500001000979549311"


def test_accepts_a_valid_brazilian_iban_grouped_or_not_in_any_case() -> None:
    """Spaces and case do not matter once normalised (C-NORM-3, C-NORM-5)."""
    assert iban.is_valid(VALID)
    assert iban.is_valid("BR18 0036 0305 0000 1000 9795 493C 1")
    assert iban.is_valid("br1800360305000010009795493c1")
    assert iban.is_valid("BR9200000000000010000000001C1")


def test_accepts_any_ascii_letter_or_digit_as_the_account_type_and_holder() -> None:
    """Account type and holder are not checked (DEC-107, DEC-108)."""
    assert iban.is_valid(HOLDER_ZERO)
    assert iban.is_valid(TYPE_ONE)


def test_rejects_a_wrong_check_pair_and_a_pair_out_of_range() -> None:
    """The pair must be 02 to 98 and the mod-97 check must hold (R3, R4)."""
    assert not iban.is_valid("BR9800360305000010009795493C1")
    assert not iban.is_valid("BR0000360305000010009795493C1")
    assert not iban.is_valid("BR0100360305000010009795493C1")
    assert not iban.is_valid("BR1800360305000020009795493C1")


def test_rejects_another_country_a_wrong_length_and_a_bad_separator() -> None:
    """Only BR and 29 characters pass; separators other than a space do not (R1, C-NORM-3)."""
    assert not iban.is_valid("PT1800360305000010009795493C1")
    assert not iban.is_valid("BR1800360305000010009795493")
    assert not iban.is_valid("BR1800360305000010009795493C10")
    assert not iban.is_valid("BR18.0036.0305.0000.1000.9795.493C.1")
    assert not iban.is_valid("")
    assert not iban.is_valid("BR" + "1" * 255)


def test_is_valid_gives_false_for_a_value_that_is_not_a_string() -> None:
    """A non-string is not a value: the predicate answers false (C-NORM-1)."""
    assert not iban.is_valid(cast("str", 29))


def test_format_groups_by_four_with_a_last_group_of_one() -> None:
    """Format applies the mask, and does not check the check digits."""
    assert iban.format(VALID) == "BR18 0036 0305 0000 1000 9795 493C 1"
    assert iban.format("br1800360305000010009795493c1") == "BR18 0036 0305 0000 1000 9795 493C 1"
    assert iban.format("BR9800360305000010009795493C1") == "BR98 0036 0305 0000 1000 9795 493C 1"


def test_parse_gives_the_29_character_form_without_checking_the_digits() -> None:
    """Parse returns the canonical form; check digits are not checked here."""
    assert iban.parse("BR18 0036 0305 0000 1000 9795 493C 1") == VALID
    assert iban.parse("BR9800360305000010009795493C1") == "BR9800360305000010009795493C1"


WRONG_SHAPE: list[tuple[Callable[[object], object], str, str]] = [
    (lambda v: iban.format(cast("str", v)), "BR180036030500001000979549", "iban.R1"),
    (lambda v: iban.parse(cast("str", v)), "XR1800360305000010009795493C1", "iban.R2"),
    (lambda v: iban.get_info(cast("str", v)), "PT1800360305000010009795493C1", "iban.R2"),
]


@pytest.mark.parametrize(("call", "value", "rule"), WRONG_SHAPE)
def test_wrong_shape_raises_invalid_input_naming_the_rule_broken(
    call: Callable[[object], object],
    value: str,
    rule: str,
) -> None:
    """A wrong length gives iban.R1 and a wrong country iban.R2 (C-ERR-3)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        call(value)
    assert caught.value.kind == ErrorKind.INVALID_INPUT
    assert caught.value.rule == rule


def test_get_info_returns_the_parts_of_a_valid_iban() -> None:
    """ISPB, branch, account, account type and holder (positions 5 to 29)."""
    assert iban.get_info("BR9200000000000010000000001C1") == iban.IbanInfo(
        ispb="00000000",
        branch="00001",
        account="0000000001",
        account_type="C",
        holder="1",
    )
    assert iban.get_info("br1800360305000010009795493c1") == iban.IbanInfo(
        ispb="00360305",
        branch="00001",
        account="0009795493",
        account_type="C",
        holder="1",
    )
    assert iban.get_info(HOLDER_ZERO).holder == "0"
    assert iban.get_info(TYPE_ONE).account_type == "1"


@pytest.mark.parametrize(
    ("value", "rule"),
    [
        ("BR0000360305000010009795493C1", "iban.R3"),
        ("BR9800360305000010009795493C1", "iban.R4"),
    ],
)
def test_get_info_names_the_check_that_failed(value: str, rule: str) -> None:
    """R3 for a pair out of range, R4 for a pair that does not match (invalid_check_digit)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        iban.get_info(value)
    assert caught.value.kind == ErrorKind.INVALID_CHECK_DIGIT
    assert caught.value.rule == rule
