# Copyright 2023-2026 Pietro Bondioli
"""CFOP, the fiscal operation code (cfop.R1 to cfop.R7)."""

from typing import cast

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, cfop
from brasil_interface.cfop import CfopInfo


def test_is_valid_accepts_the_codes_of_the_table_with_or_without_the_dot_and_with_spaces() -> None:
    """The dot, the spaces at the ends and inside are removed before the check (R2, R3)."""
    assert cfop.is_valid("5.102")
    assert cfop.is_valid("5102")
    assert cfop.is_valid(" 5 102 ")
    assert cfop.is_valid("1.255")
    assert cfop.is_valid("5.949")


@pytest.mark.parametrize(
    "value",
    [
        "1.100",
        "5.900",
        "4.102",
        "9.102",
        "5.99",
        "5.9999",
        "5,102",
        "\uff15.\uff11\uff10\uff12",
        "",
    ],
)
def test_is_valid_rejects_group_rows_unknown_groups_and_wrong_shapes(value: str) -> None:
    """Group rows, groups 4 and 9, a wrong length and a stray character are not codes."""
    assert not cfop.is_valid(value)


def test_is_valid_is_false_for_a_value_that_is_not_text_or_is_over_the_cap() -> None:
    """A non-string or a value over 256 code points is false, never a raise (C-NORM-8)."""
    assert not cfop.is_valid(cast("str", None))
    assert not cfop.is_valid("5" * 257)


def test_get_returns_the_record_of_a_code_in_the_x_xxx_form() -> None:
    """The record: the code, the wording in force, the direction and the destination (R4)."""
    assert cfop.get("1.101") == CfopInfo(
        code="1.101",
        description="Compra para industrialização ou produção rural.",
        direction="inbound",
        destination="state",
    )
    info = cfop.get("5102")
    assert info is not None
    assert (info.code, info.direction, info.destination) == ("5.102", "outbound", "state")
    assert cfop.get("2.101") == CfopInfo(
        "2.101",
        "Compra para industrialização ou produção rural.",
        "inbound",
        "otherStates",
    )
    info3 = cfop.get("3.101")
    assert info3 is not None
    assert (info3.direction, info3.destination) == ("inbound", "abroad")
    info6 = cfop.get("6.101")
    assert info6 is not None
    assert (info6.direction, info6.destination) == ("outbound", "otherStates")


def test_get_gives_the_wording_in_force_of_7_667() -> None:
    """7.667 carries the wording of Ajuste SINIEF 39/25 (R5)."""
    assert cfop.get("7.667") == CfopInfo(
        code="7.667",
        description="Saída de combustíveis ou lubrificantes a consumidor ou usuário final.",
        direction="outbound",
        destination="abroad",
    )


@pytest.mark.parametrize("value", ["1.100", "4.102", "5.9999", "", "   ", cast("str", None)])
def test_get_gives_none_for_a_group_row_an_unknown_code_or_a_malformed_key(value: str) -> None:
    """Get never raises for its key: none for anything outside the 619 codes (C-NULL-1)."""
    assert cfop.get(value) is None


def test_format_masks_the_code_as_x_xxx() -> None:
    """Format gives the d.ddd mask (R6), after trimming and removing separators."""
    assert cfop.format("5102") == "5.102"
    assert cfop.format(" 5 102 ") == "5.102"
    assert cfop.format("9102") == "9.102"


@pytest.mark.parametrize(
    ("value", "rule"),
    [
        ("510", "cfop.R1"),
        ("5x02", "cfop.R1"),
        ("", "cfop.R1"),
        ("5" * 300, "cfop.R1"),
        (cast("str", None), "cfop.R1"),
        ("5,102", "cfop.R2"),
        ("5x,02", "cfop.R2"),
    ],
)
def test_bad_values_raise_invalid_input_naming_the_rule_broken(value: str, rule: str) -> None:
    """Each wrong shape names its rule: R1 for the length or a letter, R2 for another symbol."""
    for call, fn in ((cfop.format, "cfop.format"), (cfop.parse, "cfop.parse")):
        with pytest.raises(BrasilInterfaceError) as caught:
            call(value)
        assert caught.value.kind == ErrorKind.INVALID_INPUT
        assert caught.value.function == fn
        assert caught.value.rule == rule


def test_parse_returns_the_four_digit_form_without_checking_the_table() -> None:
    """Parse gives the 4 digits (R7), even for a code that is not in the table."""
    assert cfop.parse("5.102") == "5102"
    assert cfop.parse("9.102") == "9102"
