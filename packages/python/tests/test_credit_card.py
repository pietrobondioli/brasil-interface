# Copyright 2023-2026 Pietro Bondioli
"""Credit card number (creditCard.R1 to R7): the value never raises (C-SIG-1)."""

from typing import cast

from brasil_interface import credit_card


def test_non_text_and_over_the_cap_are_false() -> None:
    """A non-string or a value over 256 characters is not a number (C-NORM-1, C-NORM-8)."""
    assert not credit_card.is_valid(cast("str", 4242424242424242))
    assert not credit_card.is_valid("4" * 257)


def test_only_the_ascii_space_separates() -> None:
    """Spaces between the digits are removed; a tab is not a separator (creditCard.R2)."""
    assert credit_card.is_valid(" 4242 4242 4242 4242 ")
    assert not credit_card.is_valid("4242\t4242424242424242")
