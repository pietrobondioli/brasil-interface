# Copyright 2023-2026 Pietro Bondioli
"""NCM, the goods nomenclature item (ncm.R1 to R3)."""

from typing import cast

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, ncm


def test_is_valid_accepts_an_item_with_dots_without_them_or_with_spaces() -> None:
    """The dot and the space are removed at any position before the check (R1, R2)."""
    assert ncm.is_valid("0101.21.00")
    assert ncm.is_valid("01012100")
    assert ncm.is_valid("0101 21 00")
    assert ncm.is_valid("0101 .21.00")
    assert ncm.is_valid(" 9706.90.00 ")


@pytest.mark.parametrize(
    "value",
    ["0101.2", "0101.21", "0102.29.1", "0101.21.01", "0101.21.00 Ex 01", "0101.21.0A", "", "   "],
)
def test_is_valid_rejects_a_heading_an_unknown_item_and_a_letter(value: str) -> None:
    """A heading, a subheading, a subdivision, an unknown item or a letter is not an item."""
    assert not ncm.is_valid(value)


def test_a_dot_outside_the_printed_places_is_r3() -> None:
    """A dot of a complete code counts only at NNNN.NN.NN (DEC-244): elsewhere it is R3."""
    assert not ncm.is_valid("01.01.21.00")
    assert not ncm.is_valid("0101.2100")
    for fn in (ncm.format, ncm.parse):
        with pytest.raises(BrasilInterfaceError) as caught:
            fn("0101.2100")
        assert caught.value.rule == "ncm.R3"


def test_is_valid_is_false_for_a_value_that_is_not_text_or_is_over_the_cap() -> None:
    """A non-string or a value over 256 code points is false, never a raise (C-NORM-8)."""
    assert not ncm.is_valid(cast("str", None))
    assert not ncm.is_valid("0" * 257)


def test_format_masks_the_item_as_nnnn_nn_nn() -> None:
    """Format gives the dddd.dd.dd mask (R3), without checking the table."""
    assert ncm.format("01012100") == "0101.21.00"
    assert ncm.format("0101.21.01") == "0101.21.01"
    assert ncm.format(" 0101 21 00 ") == "0101.21.00"


def test_parse_returns_the_eight_digits() -> None:
    """Parse gives the eight digits (R3), without checking the table."""
    assert ncm.parse("0101.21.00") == "01012100"
    assert ncm.parse(" 0101 21 00 ") == "01012100"
    assert ncm.parse("0101.21.01") == "01012101"


@pytest.mark.parametrize("value", ["0101.21", "0101-21.00", "", "0" * 257, cast("str", None)])
def test_format_and_parse_raise_invalid_input_with_rule_r1(value: str) -> None:
    """A value of the wrong shape raises invalid_input naming ncm.R1 (DEC-242)."""
    for call, fn in ((ncm.format, "ncm.format"), (ncm.parse, "ncm.parse")):
        with pytest.raises(BrasilInterfaceError) as caught:
            call(value)
        assert caught.value.kind == ErrorKind.INVALID_INPUT
        assert caught.value.function == fn
        assert caught.value.rule == "ncm.R1"
