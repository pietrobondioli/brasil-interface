# Copyright 2023-2026 Pietro Bondioli
"""CEP (cep.R1 to cep.R8)."""

import re
from collections.abc import Callable
from typing import cast

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, cep


def test_is_valid_takes_the_shape_only() -> None:
    """Eight digits after trim and separators pass; any other shape fails (R4, R5)."""
    assert cep.is_valid("01311-000")
    assert cep.is_valid(" 01310.100 ")
    assert cep.is_valid("01310100")
    assert cep.is_valid("00000000")
    assert not cep.is_valid("1310100")
    assert not cep.is_valid("013101000")
    assert not cep.is_valid("01310/100")
    assert not cep.is_valid("01310-10a")
    assert not cep.is_valid("\uff10\uff11\uff13\uff11\uff10\uff11\uff10\uff10")


def test_is_valid_never_raises_for_a_value_that_is_not_text() -> None:
    """A non-string is not a value: the predicate answers false (C-NORM-1)."""
    assert not cep.is_valid(cast("str", None))
    assert not cep.is_valid(cast("str", 1310100))


def test_is_valid_is_false_over_the_length_cap() -> None:
    """A raw value over 256 code points is false, even with a valid CEP inside (C-NORM-8)."""
    assert not cep.is_valid("0" * 8 + " " * 249)


def test_format_applies_the_mask() -> None:
    """Format returns 00000-000 for any accepted spelling (R6)."""
    assert cep.format("01310100") == "01310-100"
    assert cep.format("01310-100") == "01310-100"
    assert cep.format("01311-000") == "01311-000"


@pytest.mark.parametrize(
    ("value", "rule"),
    [
        ("", "cep.R1"),
        ("1310100", "cep.R1"),
        ("013101000", "cep.R1"),
        ("01310/100", "cep.R2"),
        ("01310-10a", "cep.R3"),
        ("0131a/100", "cep.R2"),
        ("\uff10\uff11\uff13\uff11\uff10\uff11\uff10\uff10", "cep.R3"),
        (cast("str", None), "cep.R1"),
    ],
)
def test_format_raises_invalid_input_naming_the_rule_broken(value: str, rule: str) -> None:
    """A bad value raises invalid_input and names the rule it breaks (C-ERR-3)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        cep.format(value)
    assert caught.value.kind == ErrorKind.INVALID_INPUT
    assert caught.value.function == "cep.format"
    assert caught.value.rule == rule


@pytest.mark.parametrize(
    ("value", "rule"),
    [
        ("0000", "cep.R1"),
        ("0000/000", "cep.R2"),
    ],
)
def test_get_state_checks_the_shape_before_the_range(value: str, rule: str) -> None:
    """A wrong shape is invalid_input even when it sorts below 01000000 (R1 to R3 before R21)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        cep.get_state(value)
    assert caught.value.kind == ErrorKind.INVALID_INPUT
    assert caught.value.function == "cep.getState"
    assert caught.value.rule == rule


def test_generate_returns_a_valid_cep() -> None:
    """Generated values are 8 digits and pass isValid (R7)."""
    for _ in range(50):
        value = cep.generate()
        assert re.fullmatch(r"[0-9]{8}", value)
        assert cep.is_valid(value)


def test_generate_formatted_returns_the_mask() -> None:
    """With formatted true the value has the 00000-000 mask (R6)."""
    for _ in range(50):
        assert re.fullmatch(r"[0-9]{5}-[0-9]{3}", cep.generate(formatted=True))


def test_generate_takes_the_drawn_digits(draws: Callable[[str], None]) -> None:
    """The generator uses one uniform draw per digit, in order."""
    draws("12345678")
    assert cep.generate() == "12345678"
    draws("12345678")
    assert cep.generate(formatted=True) == "12345-678"


def test_generate_rejects_a_formatted_that_is_not_a_bool() -> None:
    """A bad option is invalid_argument, names the option and cep.generate (C-OPT-2)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        cep.generate(formatted=cast("bool", "yes"))
    assert caught.value.kind == ErrorKind.INVALID_ARGUMENT
    assert caught.value.function == "cep.generate"
    assert caught.value.field == "formatted"
    assert caught.value.rule == "C-OPT-2"
