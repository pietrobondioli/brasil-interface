# Copyright 2023-2026 Pietro Bondioli
"""CST IBS/CBS, the tax situation code (cstIbsCbs.R1 to R3)."""

from typing import cast

import pytest

from brasil_interface import cst_ibs_cbs
from brasil_interface.cst_ibs_cbs import CstIbsCbsInfo


def test_is_valid_accepts_the_three_digits_with_spaces_at_any_place_and_at_the_ends() -> None:
    """Spaces at the ends and inside are removed before the check (R1, R2)."""
    assert cst_ibs_cbs.is_valid("830")
    assert cst_ibs_cbs.is_valid(" 410 ")
    assert cst_ibs_cbs.is_valid("4 10")


@pytest.mark.parametrize("value", ["001", "00", "0000", "41O", "", "   "])
def test_is_valid_rejects_codes_not_on_the_page_and_wrong_shapes(value: str) -> None:
    """A code not on the page, a wrong length and a letter O are not codes (R1, R2)."""
    assert not cst_ibs_cbs.is_valid(value)


def test_is_valid_is_false_for_a_value_that_is_not_text_or_is_over_the_cap() -> None:
    """A non-string or a value over 256 code points is false, never a raise (C-NORM-8)."""
    assert not cst_ibs_cbs.is_valid(cast("str", None))
    assert not cst_ibs_cbs.is_valid("4" * 257)


def test_get_returns_the_record_of_a_code() -> None:
    """The record: the code and the description on the page (R3)."""
    assert cst_ibs_cbs.get("410") == CstIbsCbsInfo(
        code="410",
        description="Imunidade e não incidência",
        valid_from="2025-05-01",
        valid_until=None,
    )
    info = cst_ibs_cbs.get("550")
    assert info is not None
    assert info.description == "Suspensão"


@pytest.mark.parametrize("value", ["001", "41O", "", cast("str", None)])
def test_get_gives_none_for_an_unknown_code_or_a_malformed_key(value: str) -> None:
    """Get never raises for its key: none for anything outside the 18 codes (C-NULL-1)."""
    assert cst_ibs_cbs.get(value) is None
