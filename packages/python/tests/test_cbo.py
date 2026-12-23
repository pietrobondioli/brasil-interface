# Copyright 2023-2026 Pietro Bondioli
"""CBO 2002 (cbo.R1 to cbo.R6)."""

from collections.abc import Callable

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, cbo
from brasil_interface._data_cbo_cbo import CBO_CBO

SPACE = " "
ASTRAL = "\U0001f642"


def _rule(call: Callable[[], object]) -> str:
    with pytest.raises(BrasilInterfaceError) as caught:
        call()
    assert caught.value.kind is ErrorKind.INVALID_INPUT
    return caught.value.rule


def test_accepts_six_digits_or_the_printed_form_with_spaces_at_any_place() -> None:
    assert cbo.parse("010105") == "010105"
    assert cbo.parse("0101-05") == "010105"
    assert cbo.parse(" 0101 - 05 ") == "010105"
    assert cbo.parse("010 105") == "010105"
    assert cbo.parse("010105\n") == "010105"


def test_formats_the_printed_mask_without_checking_the_list() -> None:
    assert cbo.format("612510") == "6125-10"
    assert cbo.format("010106") == "0101-06"


@pytest.mark.parametrize("value", ["0101.05", "010-105", "01010-5", "010105-", "0101\n05", "01.A"])
def test_refuses_a_symbol_with_cbo_r2(value: str) -> None:
    assert _rule(lambda: cbo.parse(value)) == "cbo.R2"


@pytest.mark.parametrize("value", ["01010", "0101050", "0101-5", "0101O5", "０１０１０５", "010105é", "", "   "])
def test_refuses_a_wrong_length_or_a_letter_or_a_digit_outside_ascii_with_cbo_r1(value: str) -> None:
    assert _rule(lambda: cbo.format(value)) == "cbo.R1"


def test_gives_the_cap_before_the_symbol_and_the_symbol_before_the_length() -> None:
    assert _rule(lambda: cbo.parse("." + SPACE * 256)) == "cbo.R1"
    assert _rule(lambda: cbo.parse("01.A")) == "cbo.R2"


def test_counts_the_cap_in_code_points_before_the_trim() -> None:
    assert cbo.is_valid("010105" + SPACE * 250)
    assert not cbo.is_valid("010105" + SPACE * 251)
    assert _rule(lambda: cbo.parse("." + ASTRAL * 129)) == "cbo.R2"
    assert _rule(lambda: cbo.parse("." + ASTRAL * 256)) == "cbo.R1"


def test_never_raises_for_is_valid_or_get_on_a_bad_value() -> None:
    assert not cbo.is_valid(None)  # type: ignore[arg-type]
    assert not cbo.is_valid(10105)  # type: ignore[arg-type]
    assert cbo.get(None) is None  # type: ignore[arg-type]
    assert cbo.get("0101.05") is None


def test_looks_up_the_record_of_a_code() -> None:
    assert cbo.get("0101-05") == cbo.CboInfo("010105", "Oficial general da aeronáutica")
    assert cbo.get("251205") == cbo.CboInfo("251205", "Economista")
    assert cbo.get("010106") is None
    assert not cbo.is_valid("010106")


def test_every_row_of_the_table_passes_is_valid_and_gives_its_title() -> None:
    assert len(CBO_CBO) == 2694
    for row in CBO_CBO:
        assert cbo.is_valid(row.code)
        assert cbo.get(row.code) == cbo.CboInfo(row.code, row.title)
