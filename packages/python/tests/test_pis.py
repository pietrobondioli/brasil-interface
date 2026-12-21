# Copyright 2023-2026 Pietro Bondioli
"""PIS (pis.R1 to pis.R9)."""

from collections.abc import Callable

from brasil_interface import pis


def test_valid_and_invalid() -> None:
    """A correct check digit passes; a wrong one fails."""
    assert pis.is_valid("120.12345.67-2")
    assert not pis.is_valid("120.12345.67-3")


def test_all_zero_is_invalid() -> None:
    """00000000000 passes the check digit but fails R6."""
    assert not pis.is_valid("00000000000")


def test_format_and_generate() -> None:
    """Format applies the mask; generate is valid and never all zero."""
    assert pis.format("12012345672") == "120.12345.67-2"
    assert all(pis.is_valid(pis.generate()) for _ in range(50))


def test_generate_draws_again_when_the_base_is_all_zero(draws: Callable[[str], None]) -> None:
    """Ten zeros give 00000000000, which R6 rejects; the next draw gives 12345678900."""
    draws("0" * 10 + "1234567890")
    assert pis.generate() == "12345678900"
