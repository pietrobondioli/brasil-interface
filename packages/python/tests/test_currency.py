# Copyright 2023-2026 Pietro Bondioli
"""Parsing the display amount to the canonical one (currency.R20 to R23)."""

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, currency


def test_parses_the_display_form_to_the_canonical_form() -> None:
    """The R$ prefix and the dots are optional, and the leading zeros go (currency.R20)."""
    assert currency.parse("R$ 1.234,56") == "1234.56"
    assert currency.parse("1.234,56") == "1234.56"
    assert currency.parse("R$ 1234567,89") == "1234567.89"
    assert currency.parse("R$ 0,50") == "0.50"
    assert currency.parse("R$ 00,00") == "0.00"


def test_trims_the_value_first() -> None:
    """Spaces at the ends are removed before the shape is read (C-NORM-2)."""
    assert currency.parse("  R$ 12,00\t") == "12.00"


def test_rejects_a_value_that_is_not_text_under_r20() -> None:
    """A non-string is invalid_input under currency.R20."""
    with pytest.raises(BrasilInterfaceError) as caught:
        currency.parse(1234.56)  # type: ignore[arg-type]
    assert caught.value.kind == ErrorKind.INVALID_INPUT
    assert caught.value.rule == "currency.R20"


@pytest.mark.parametrize("value", ["R$1.234,56", "1234.56", "R$ 0,5", "R$ 1,234"])
def test_rejects_another_shape_under_r20(value: str) -> None:
    """A value of the wrong shape, with no misplaced dots, is currency.R20."""
    with pytest.raises(BrasilInterfaceError) as caught:
        currency.parse(value)
    assert caught.value.kind == ErrorKind.INVALID_INPUT
    assert caught.value.rule == "currency.R20"


@pytest.mark.parametrize("value", ["12.34,56", "R$ 1.2345,67", "1.23.4,56"])
def test_rejects_misplaced_thousands_dots_under_r21(value: str) -> None:
    """Dots that are not in groups of three are currency.R21."""
    with pytest.raises(BrasilInterfaceError) as caught:
        currency.parse(value)
    assert caught.value.kind == ErrorKind.INVALID_INPUT
    assert caught.value.rule == "currency.R21"


@pytest.mark.parametrize("value", ["-1,00", "R$ -1,00"])
def test_rejects_a_sign_under_r23(value: str) -> None:
    """A minus sign is currency.R23."""
    with pytest.raises(BrasilInterfaceError) as caught:
        currency.parse(value)
    assert caught.value.rule == "currency.R23"


def test_rejects_a_value_over_the_cap_under_r23() -> None:
    """More than 256 code points is currency.R23."""
    with pytest.raises(BrasilInterfaceError) as caught:
        currency.parse("1" * 300)
    assert caught.value.kind == ErrorKind.INVALID_INPUT
    assert caught.value.rule == "currency.R23"
