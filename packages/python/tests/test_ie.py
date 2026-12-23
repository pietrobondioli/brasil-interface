# Copyright 2023-2026 Pietro Bondioli
"""State registration, SP only (ie.R1, ie.R10): generate, and the UF and option checks."""

import re
from collections.abc import Callable
from typing import cast

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, ie

COMMERCIAL = re.compile(r"[0-9]{12}")
MASKED = re.compile(r"[0-9]{3}\.[0-9]{3}\.[0-9]{3}\.[0-9]{3}")
UFS_ON_HOLD = [
    "AC",
    "AL",
    "AP",
    "AM",
    "BA",
    "CE",
    "DF",
    "ES",
    "GO",
    "MA",
    "MT",
    "MS",
    "MG",
    "PA",
    "PB",
    "PR",
    "PE",
    "PI",
    "RJ",
    "RN",
    "RS",
    "RO",
    "RR",
    "SC",
    "SE",
    "TO",
]


def test_generate_sp_is_valid_for_many_draws() -> None:
    """Every generated SP number is 12 digits and passes isValid (ie.R10)."""
    for _ in range(2000):
        value = ie.generate("SP")
        assert COMMERCIAL.fullmatch(value)
        assert ie.is_valid(value, "SP")


def test_generate_formatted_takes_the_display_mask() -> None:
    """Formatted true gives ddd.ddd.ddd.ddd and the same check digits (ie.R7, ie.R10)."""
    for _ in range(100):
        value = ie.generate("SP", formatted=True)
        assert MASKED.fullmatch(value)
        assert ie.is_valid(value, "SP")


def test_generate_places_the_check_digits_at_positions_9_and_12(
    draws: Callable[[str], None],
) -> None:
    """Positions 1-8 and 10-11 come from the draws; DV1 (9) and DV2 (12) are computed (R3, R4)."""
    draws("11004249" + "11")
    assert ie.generate("SP") == "110042490114"
    draws("11004249" + "11")
    assert ie.generate("sp", formatted=True) == "110.042.490.114"


def test_generate_takes_the_uf_after_trimming_and_folding_case() -> None:
    """The UF is read as ie.R1 says: edge spaces removed, case ignored."""
    assert COMMERCIAL.fullmatch(ie.generate(" sp "))


@pytest.mark.parametrize("uf", UFS_ON_HOLD)
def test_generate_for_each_uf_on_hold_is_unsupported(uf: str) -> None:
    """The 26 UFs other than SP are unsupported with ie.R1."""
    with pytest.raises(BrasilInterfaceError) as caught:
        ie.generate(uf)
    assert caught.value.kind is ErrorKind.UNSUPPORTED
    assert caught.value.function == "ie.generate"
    assert caught.value.rule == "ie.R1"


@pytest.mark.parametrize("uf", ["XX", "SPX", "", "S P", cast("str", None)])
def test_generate_for_a_code_that_is_not_one_of_the_27_is_invalid_argument(uf: str) -> None:
    """A code that is not one of the 27 gives invalid_argument on the field uf (ie.R1)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        ie.generate(uf)
    assert caught.value.kind is ErrorKind.INVALID_ARGUMENT
    assert caught.value.field == "uf"


def test_generate_checks_the_option_before_the_uf() -> None:
    """The option is checked before the UF: a bad option wins over a UF on hold (ie.R10)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        ie.generate("MG", formatted=cast("bool", "yes"))
    assert caught.value.kind is ErrorKind.INVALID_ARGUMENT
    assert caught.value.field == "formatted"
