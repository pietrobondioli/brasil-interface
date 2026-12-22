# Copyright 2023-2026 Pietro Bondioli
"""ICMS CST: origin from Table A and a Table B code in force (cst.R1 to cst.R5)."""

from typing import cast

import pytest

from brasil_interface import cst


@pytest.mark.parametrize(
    "value",
    ["000", "102", "590", "500", "051", "090", "040", "041", "015", "053", "061", "070", " 590 "],
)
def test_is_valid_accepts_an_origin_from_0_to_8_with_a_table_b_code_in_force(value: str) -> None:
    """An origin digit 0 to 8 and one of the 15 Table B codes in force (R3, R4)."""
    assert cst.is_valid(value)


@pytest.mark.parametrize(
    "value",
    [
        "012",
        "013",
        "052",
        "072",
        "074",
        "101",
        "900",
        "930",
        "00",
        "0000",
        "A00",
        "0A0",
        "0 00",
        "",
        "   ",
        "0" * 257,
    ],
)
def test_is_valid_rejects_revoked_codes_an_origin_of_9_and_wrong_shapes(value: str) -> None:
    """Revoked codes, a code outside Table B, origin 9 and a wrong shape are not CSTs (R1 to R5)."""
    assert not cst.is_valid(value)


def test_is_valid_gives_false_not_a_raise_for_a_value_that_is_not_a_string() -> None:
    """A non-string is not a value: the predicate answers false (C-NORM-1)."""
    assert not cst.is_valid(cast("str", None))
