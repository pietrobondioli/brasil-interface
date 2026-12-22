# Copyright 2023-2026 Pietro Bondioli
"""Phone (phone.R1 to R12): rule ids of the errors, and values the cases do not reach."""

import re
from typing import cast

import pytest

from brasil_interface import phone
from brasil_interface.errors import BrasilInterfaceError, ErrorKind


def test_a_value_that_is_not_a_string_is_not_valid() -> None:
    """A non-string value gives False, and never raises (C-SIG-1)."""
    assert phone.is_valid(cast("str", 12)) is False


@pytest.mark.parametrize(
    ("value", "rule"),
    [
        ("+55 11 99999-9999", "phone.R2"),
        ("1133333", "phone.R1"),
        ("11 66666-6666", "phone.R4"),
        ("1199999999", "phone.R5"),
    ],
)
def test_format_names_the_failing_rule(value: str, rule: str) -> None:
    """R2 for a plus sign, R1 for the length, R4 or R5 for the subscriber."""
    with pytest.raises(BrasilInterfaceError) as caught:
        phone.format(value)
    assert caught.value.kind is ErrorKind.INVALID_INPUT
    assert caught.value.function == "phone.format"
    assert caught.value.rule == rule
    assert caught.value.message.startswith("phone.format: ")


def test_format_of_a_non_string_is_r1() -> None:
    """A non-string is a shape error: invalid_input with R1."""
    with pytest.raises(BrasilInterfaceError) as caught:
        phone.format(cast("str", 12))
    assert (caught.value.kind, caught.value.rule) == (ErrorKind.INVALID_INPUT, "phone.R1")


def test_format_masks_fixed_and_mobile_numbers() -> None:
    """R10: the fixed mask is 4-4 digits, the mobile mask 5-4."""
    assert phone.format("1133333333") == "11 3333-3333"
    assert phone.format("11999999999") == "11 99999-9999"


def test_the_subscriber_rule_depends_on_the_length() -> None:
    """R4: 9 digits start 7 to 9. R5: 8 digits start 2 to 6."""
    assert phone.is_valid("11 97666-6666") is True
    assert phone.is_valid("11 67666-6666") is False
    assert phone.is_valid("11 2666-6666") is True
    assert phone.is_valid("11 7666-6666") is False


def test_a_ddd_outside_the_table_is_not_valid() -> None:
    """R3: 10 is not a DDD, so an otherwise good number is not valid."""
    assert phone.is_valid("10 99999-9999") is False


@pytest.mark.parametrize(
    ("value", "want"),
    [
        ("+55 11 99999-9999", "11 99999-9999"),
        ("  +55 (11) 99999-9999  ", "(11) 99999-9999"),
        ("55 3333-3333", "55 3333-3333"),
        ("+1 (2)99999-9999", "+1 (2)99999-9999"),
    ],
)
def test_remove_international_dialing_code_keeps_the_rest(value: str, want: str) -> None:
    """R9: a leading +55 and the blanks after it go; other values come back unchanged."""
    assert phone.remove_international_dialing_code(value) == want


@pytest.mark.parametrize("value", ["", "   ", "+55", "+55   "])
def test_remove_international_dialing_code_needs_a_number_left(value: str) -> None:
    """R9: an empty value, or nothing after +55, is invalid_input."""
    with pytest.raises(BrasilInterfaceError) as caught:
        phone.remove_international_dialing_code(value)
    assert caught.value.kind is ErrorKind.INVALID_INPUT
    assert caught.value.function == "phone.removeInternationalDialingCode"
    assert caught.value.rule == "phone.R9"


def test_remove_international_dialing_code_of_a_non_string_is_r9() -> None:
    """A non-string value is the empty case of R9."""
    with pytest.raises(BrasilInterfaceError) as caught:
        phone.remove_international_dialing_code(cast("str", 12))
    assert caught.value.rule == "phone.R9"


def test_generate_passes_is_valid_in_both_forms() -> None:
    """Every generated number is a mobile number that passes isValid, plain or formatted."""
    for _ in range(100):
        plain = phone.generate()
        assert re.fullmatch(r"[0-9]{2}9[0-9]{8}", plain)
        assert phone.is_valid(plain)
        assert phone.is_valid(phone.generate(formatted=True))


def test_generate_rejects_a_non_bool_option() -> None:
    """C-OPT-2: formatted must be a bool, invalid_argument otherwise."""
    with pytest.raises(BrasilInterfaceError) as caught:
        phone.generate(formatted=cast("bool", "yes"))
    assert caught.value.kind is ErrorKind.INVALID_ARGUMENT
    assert caught.value.field == "formatted"
