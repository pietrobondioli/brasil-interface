# Copyright 2023-2026 Pietro Bondioli
"""CPF (cpf.R1 to cpf.R11)."""

from collections.abc import Callable
from typing import cast

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, cpf

FORMATTED_LENGTH = 14


def test_is_valid_accepts_separators_and_rejects_wrong_digit() -> None:
    """Separators are removed (R2); a wrong second check digit fails (R4)."""
    assert cpf.is_valid("172.868.097-25")
    assert not cpf.is_valid("17286809726")


def test_all_same_digits_are_invalid() -> None:
    """Eleven equal digits pass the check digits but fail R5."""
    assert not cpf.is_valid("11111111111")


def test_format_and_obfuscate() -> None:
    """The mask is `ddd.ddd.ddd-dd`; obfuscate hides positions 1-3 and 10-11 (R8)."""
    assert cpf.format("17286809725") == "172.868.097-25"
    assert cpf.format("17286809725", obfuscate=True) == "***.868.097-**"


def test_generate_is_valid_and_formatted_on_request() -> None:
    """Generated values pass isValid and take the mask when asked."""
    for _ in range(50):
        value = cpf.generate()
        assert cpf.is_valid(value)
        assert cpf.parse(cpf.format(value)) == value
    assert len(cpf.generate(formatted=True)) == FORMATTED_LENGTH


def test_generate_retries_an_all_same_draw(draws: Callable[[str], None]) -> None:
    """Nine zeros give 00000000000, which R5 rejects; the next draw gives 17286809725."""
    draws("0" * 9 + "172868097")
    assert cpf.generate() == "17286809725"


def test_get_info_returns_region_states() -> None:
    """Position 9 gives the region; region 1 is DF, GO, MS, MT, TO (R6)."""
    info = cpf.get_info("00000000191")
    assert info.fiscal_region == "1"
    assert info.states == ("DF", "GO", "MS", "MT", "TO")


def test_non_bool_option_is_invalid_argument() -> None:
    """A wrong-type option value raises invalid_argument (C-OPT-2), it is not read as true."""
    with pytest.raises(BrasilInterfaceError) as ctx:
        cpf.format("17286809725", obfuscate=cast("bool", "yes"))
    assert ctx.value.kind == ErrorKind.INVALID_ARGUMENT


def test_get_info_rejects_bad_check_digit() -> None:
    """A wrong check digit is invalid_check_digit, not invalid_input."""
    with pytest.raises(BrasilInterfaceError) as ctx:
        cpf.get_info("17286809726")
    assert ctx.value.kind == ErrorKind.INVALID_CHECK_DIGIT


def test_get_info_names_the_check_digit_that_is_wrong() -> None:
    """DV1 wrong is cpf.R3; DV2 wrong is cpf.R4 (both come from the same check)."""
    with pytest.raises(BrasilInterfaceError) as first:
        cpf.get_info("91642478735")
    assert first.value.rule == "cpf.R3"
    with pytest.raises(BrasilInterfaceError) as second:
        cpf.get_info("17286809726")
    assert second.value.rule == "cpf.R4"
