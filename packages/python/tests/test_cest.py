# Copyright 2023-2026 Pietro Bondioli
"""CEST, the tax substitution code: format and parse only (cest.R1 to cest.R8)."""

from typing import cast

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, cest


def test_format_masks_seven_digits_as_ss_iii_ss_without_checking_the_segment_list() -> None:
    """The mask dd.ddd.dd (R7). The segment list and the items are not checked (C-SIG-2)."""
    assert cest.format("0100100") == "01.001.00"
    assert cest.format(" 01 001 00 ") == "01.001.00"
    assert cest.format("99.999.99") == "99.999.99"


def test_parse_returns_the_seven_digit_form() -> None:
    """Parse gives the bare 7 digits (R8), with or without separators."""
    assert cest.parse("01.001.00") == "0100100"
    assert cest.parse("0100100") == "0100100"
    assert cest.parse("27.000.00") == "2700000"


@pytest.mark.parametrize(
    ("value", "rule"),
    [
        ("01.001.0", "cest.R1"),
        ("01.001.0A", "cest.R1"),
        ("", "cest.R1"),
        ("0" * 300, "cest.R1"),
        (cast("str", None), "cest.R1"),
        ("01/001/00", "cest.R3"),
    ],
)
def test_bad_values_raise_invalid_input_naming_the_rule_broken(value: str, rule: str) -> None:
    """A wrong length or a letter is R1; another symbol is R3."""
    for call, fn in ((cest.format, "cest.format"), (cest.parse, "cest.parse")):
        with pytest.raises(BrasilInterfaceError) as caught:
            call(value)
        assert caught.value.kind == ErrorKind.INVALID_INPUT
        assert caught.value.function == fn
        assert caught.value.rule == rule


def test_is_valid_and_get_read_only_items_in_force() -> None:
    """The item in force is valid (R5). get gives its record, or None when there is none."""
    assert cest.is_valid("03.010.00") is True
    assert cest.is_valid("01.110.00") is False
    info = cest.get("01.001.00")
    assert info is not None
    assert (info.cest, info.segment) == ("0100100", "Autopeças")
    assert [(i.annex, i.item, i.ncm) for i in info.items] == [
        ("II", "1.0", ["3815.12.10", "3815.12.90"]),
    ]
    assert cest.get("01.110.00") is None
