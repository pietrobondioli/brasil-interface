# Copyright 2023-2026 Pietro Bondioli
"""Service list subitem, `N.NN` (serviceItem.R1 to serviceItem.R3)."""

from typing import cast

import pytest

from brasil_interface import service_item
from brasil_interface.service_item import ServiceItemInfo


@pytest.mark.parametrize("value", ["1.01", "40.01", "1.03", " 1.02 ", "1. 02"])
def test_is_valid_accepts_the_subitems_with_spaces_at_the_ends_or_inside(value: str) -> None:
    """Spaces are removed before the check; the dot stays part of the code (R2, C-NORM-3)."""
    assert service_item.is_valid(value)


@pytest.mark.parametrize(
    "value",
    ["3.01", "01.01", "41.01", "1.1", "1.0100", "1-01", "1.0a", "\uff11.\uff10\uff11", "1.01.", ""],
)
def test_is_valid_rejects_a_vetoed_subitem_a_leading_zero_and_a_wrong_shape(value: str) -> None:
    """A vetoed subitem, a leading zero, an item out of range and a stray character fail."""
    assert not service_item.is_valid(value)


def test_is_valid_is_false_for_a_value_that_is_not_text_or_is_over_the_cap() -> None:
    """A non-string or a value over 256 code points is false, never a raise (C-NORM-8)."""
    assert not service_item.is_valid(cast("str", None))
    assert not service_item.is_valid("1.01" + " " * 253)


def test_get_returns_the_subitem_with_the_wording_in_force() -> None:
    """The record: the code and the wording in force (R3)."""
    assert service_item.get("1.01") == ServiceItemInfo(
        code="1.01",
        description="Análise e desenvolvimento de sistemas.",
    )
    info = service_item.get(" 1.02 ")
    assert info is not None
    assert info.description == "Programação."
    info = service_item.get("1.03")
    assert info is not None
    assert info.description.startswith("Processamento, armazenamento ou hospedagem")


@pytest.mark.parametrize("value", ["3.01", "01.01", "41.01", "", cast("str", None)])
def test_get_gives_none_for_a_vetoed_subitem_or_a_wrong_shape(value: str) -> None:
    """Get never raises for its key: none for anything outside the 200 subitems (C-NULL-1)."""
    assert service_item.get(value) is None
