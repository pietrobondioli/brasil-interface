# Copyright 2023-2026 Pietro Bondioli
"""classTrib, the cClassTrib code (classTrib.R1 to R3)."""

from typing import cast

import pytest

from brasil_interface import class_trib
from brasil_interface.class_trib import ClassTribInfo


def test_is_valid_accepts_the_six_digits_with_spaces_at_any_place_and_at_the_ends() -> None:
    """Spaces at the ends and inside are removed before the check (R1, R2)."""
    assert class_trib.is_valid("000001")
    assert class_trib.is_valid(" 410999 ")
    assert class_trib.is_valid("41 0999")
    assert class_trib.is_valid("000006")


@pytest.mark.parametrize(
    "value",
    ["000007", "999999", "000-001", "000.001", "00001", "0000é1", "", "   "],
)
def test_is_valid_rejects_codes_not_on_the_page_and_wrong_shapes(value: str) -> None:
    """A code not on the page, a wrong length, a hyphen, a dot or a letter is not a code."""
    assert not class_trib.is_valid(value)


def test_is_valid_is_false_for_a_value_that_is_not_text_or_is_over_the_cap() -> None:
    """A non-string or a value over 256 code points is false, never a raise (C-NORM-8)."""
    assert not class_trib.is_valid(cast("str", None))
    assert not class_trib.is_valid("0" * 257)


def test_get_returns_the_record_with_its_cst() -> None:
    """The record: the code, the description on the page and the CST (R3)."""
    assert class_trib.get("550029") == ClassTribInfo(
        code="550029",
        description="Zona de Processamento de Exportação",
        cst="550",
        valid_from="2026-01-01",
        valid_until=None,
    )
    info = class_trib.get("41 0999")
    assert info is not None
    assert (info.code, info.cst) == ("410999", "410")


@pytest.mark.parametrize("value", ["000007", "000-001", "", cast("str", None)])
def test_get_gives_none_for_an_unknown_code_or_a_malformed_key(value: str) -> None:
    """Get never raises for its key: none for anything outside the 173 codes (C-NULL-1)."""
    assert class_trib.get(value) is None
