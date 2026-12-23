# Copyright 2023-2026 Pietro Bondioli
"""Pix key: the five types and the rules that refuse a value (pixKey.R1 to R9)."""

import pytest

from brasil_interface import pix_key
from brasil_interface.errors import BrasilInterfaceError, ErrorKind


@pytest.mark.parametrize(
    "value",
    [
        "+5511987654321",
        "pix@example.com",
        "52998224725",
        "11222333000181",
        "123e4567-e89b-12d3-a456-426614174000",
    ],
)
def test_a_key_of_each_type_is_valid(value: str) -> None:
    """Each of the five key types is valid by format."""
    assert pix_key.is_valid(value)


def test_a_lower_case_cnpj_shaped_key_is_refused() -> None:
    """A lower-case letter in a CNPJ-shaped key is refused (DEC-305)."""
    assert not pix_key.is_valid("1122233300018a")


def test_get_info_names_the_type() -> None:
    """get_info returns the type of a valid key."""
    assert pix_key.get_info("pix@example.com").type == "email"


@pytest.mark.parametrize(
    ("value", "rule"),
    [
        ("a@b@c", "pixKey.R9"),
        ("52998224726", "pixKey.R4"),
        ("+5501987654321", "pixKey.R2"),
        ("abc", "pixKey.R1"),
    ],
)
def test_get_info_raises_invalid_input_with_the_rule(value: str, rule: str) -> None:
    """get_info raises invalid_input and names the rule the value fails."""
    with pytest.raises(BrasilInterfaceError) as caught:
        pix_key.get_info(value)
    assert caught.value.kind is ErrorKind.INVALID_INPUT
    assert caught.value.rule == rule
