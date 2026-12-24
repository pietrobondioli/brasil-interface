# Copyright 2023-2026 Pietro Bondioli
"""CSOSN, the Simples Nacional code of Annex III-A (csosn.R1 to csosn.R5)."""

from typing import cast

import pytest

from brasil_interface import csosn


@pytest.mark.parametrize(
    "value",
    ["101", "102", "103", "201", "202", "203", "300", "400", "500", "900", " 101 ", "1 0 1"],
)
def test_is_valid_accepts_the_ten_codes_of_annex_iii_a_with_spaces_at_the_ends_or_inside(value: str) -> None:
    """The 10 codes of Annex III-A; spaces at the ends or inside are removed (R2, R3)."""
    assert csosn.is_valid(value)


@pytest.mark.parametrize(
    "value",
    ["104", "000", "012", "1001", "10", "A01", "1.01", "", "   ", "1" * 257],
)
def test_is_valid_rejects_another_code_a_wrong_length_a_letter_and_another_separator(
    value: str,
) -> None:
    """Another code, a wrong length, a letter and another separator are not CSOSN codes (R1, R2, R3)."""
    assert not csosn.is_valid(value)


def test_is_valid_gives_false_not_a_raise_for_a_value_that_is_not_a_string() -> None:
    """A non-string is not a value: the predicate answers false (C-NORM-1)."""
    assert not csosn.is_valid(cast("str", None))
