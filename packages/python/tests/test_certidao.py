# Copyright 2023-2026 Pietro Bondioli
"""Certidao, the CNM (certidao.R1 to certidao.R9)."""

from typing import cast

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, certidao

CNM = "1234562000000188"
MASKED = "123456.2.0000001-88"


def test_format_and_parse_give_the_mask_and_the_digits() -> None:
    """Format builds CCCCCC.L.NNNNNNN-DD and parse returns the 16 digits (R6, R7)."""
    assert certidao.format(CNM) == MASKED
    assert certidao.format(MASKED) == MASKED
    assert certidao.parse(MASKED) == CNM
    assert certidao.parse(f" {CNM}\n") == CNM


def test_get_info_gives_the_four_fields_from_the_bare_or_the_masked_form() -> None:
    """The four text fields (R8) from either form."""
    info = certidao.CertidaoInfo(cns="123456", book="2", number="0000001", check_digits="88")
    assert certidao.get_info(MASKED) == info
    assert certidao.get_info(CNM) == info


def test_get_info_gives_invalid_check_digit_for_dd_that_r4_does_not_give() -> None:
    """A DD that R4 does not give is invalid_check_digit; 98, not 01, for remainder 0 (DEC-293)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        certidao.get_info("123456.2.0000001-87")
    assert caught.value.kind == ErrorKind.INVALID_CHECK_DIGIT
    assert caught.value.rule == "certidao.R4"
    assert caught.value.function == "certidao.getInfo"

    with pytest.raises(BrasilInterfaceError) as caught_zero:
        certidao.get_info("970000.2.0000042-01")
    assert caught_zero.value.kind == ErrorKind.INVALID_CHECK_DIGIT
    assert caught_zero.value.rule == "certidao.R4"

    assert certidao.get_info("970000.2.0000042-98").check_digits == "98"


def test_format_and_parse_do_not_check_the_check_digits() -> None:
    """Format and parse show a value with a wrong DD as it is (R6, R7)."""
    assert certidao.format("123456.2.0000001-87") == "123456.2.0000001-87"
    assert certidao.parse("123456.2.0000001-87") == "1234562000000187"


@pytest.mark.parametrize(
    "value",
    [
        "1234.56.2000000188",
        "123456/2/0000001-88",
        "123456.2.0000001 88",
        "123456.2.0000001-88.",
        "123456.2.0000001-8",
    ],
)
def test_a_separator_in_another_place_or_a_slash_is_r2(value: str) -> None:
    """Separators are accepted only where the mask puts them (R2, DEC-292)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        certidao.format(value)
    assert caught.value.kind == ErrorKind.INVALID_INPUT
    assert caught.value.rule == "certidao.R2"


@pytest.mark.parametrize(
    ("value", "rule"),
    [
        ("123456.4.0000001-88", "certidao.R3"),
        ("123456.2.000001-88", "certidao.R2"),
        ("12345620000001AB", "certidao.R1"),
        ("", "certidao.R1"),
        ("1234562000000188" + " " * 250, "certidao.R1"),
        ("1" * 300, "certidao.R1"),
        (cast("str", None), "certidao.R1"),
        (cast("str", 1_234_562_000_000_188), "certidao.R1"),
    ],
)
def test_format_parse_and_get_info_raise_invalid_input_naming_the_rule(
    value: str,
    rule: str,
) -> None:
    """A bad shape or book raises invalid_input and names the rule (C-ERR-3)."""
    for fn in (certidao.format, certidao.parse, certidao.get_info):
        with pytest.raises(BrasilInterfaceError) as caught:
            fn(value)
        assert caught.value.kind == ErrorKind.INVALID_INPUT
        assert caught.value.rule == rule


def test_a_wrong_book_is_invalid_input_even_with_a_wrong_dd() -> None:
    """The shape checks come before the check digits (C-ERR order)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        certidao.get_info("123456.4.0000001-87")
    assert caught.value.kind == ErrorKind.INVALID_INPUT
