# Copyright 2023-2026 Pietro Bondioli
"""SUFRAMA (suframa.R1 to suframa.R8)."""

import re
from typing import cast

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, suframa


def test_is_valid_checks_the_check_digit_worked_examples() -> None:
    """The check digit is the 9th digit of the weighted sum (R5)."""
    assert suframa.is_valid("200123459")
    assert suframa.is_valid("010234560")
    assert suframa.is_valid("600100235")


def test_is_valid_pads_an_eight_digit_value_and_trims_the_ends() -> None:
    """An 8-digit value is padded to 9 before the check (R3); the ends are trimmed (C-NORM-2)."""
    assert suframa.is_valid("10234560")
    assert suframa.is_valid(" 200123459\n")
    assert not suframa.is_valid("12345678")


def test_is_valid_rejects_a_wrong_check_digit_a_zero_prefix_and_a_wrong_length() -> None:
    """A wrong check digit (R5), a 00 prefix with a right check digit (R4), a wrong length (R1)."""
    assert not suframa.is_valid("200123450")
    assert not suframa.is_valid("001234560")
    assert not suframa.is_valid("1234567890")
    assert not suframa.is_valid("")


def test_is_valid_refuses_a_separator_or_a_space_inside_the_value() -> None:
    """No separator is removed (DEC-155)."""
    assert not suframa.is_valid("20.012.345-9")
    assert not suframa.is_valid("200 123 459")


def test_is_valid_never_raises_for_a_value_that_is_not_text() -> None:
    """A non-string is not a value: the predicate answers false (C-NORM-1)."""
    assert not suframa.is_valid(cast("str", 200_123_459))
    assert not suframa.is_valid(cast("str", None))


def test_is_valid_is_false_over_the_length_cap() -> None:
    """A raw value over 256 code points is false, even with a valid registration (C-NORM-8)."""
    assert not suframa.is_valid("200123459" + " " * 250)


def test_format_and_parse_return_the_nine_digit_form() -> None:
    """Both return the 9-digit canonical form, with no check of R4 or R5 (R3, R7)."""
    assert suframa.format("12345678") == "012345678"
    assert suframa.parse("12345678") == "012345678"
    assert suframa.format("200123450") == "200123450"
    assert suframa.parse("001234560") == "001234560"
    assert suframa.format(" 200123459\n") == "200123459"


@pytest.mark.parametrize(
    ("value", "rule"),
    [
        ("", "suframa.R1"),
        ("1234567890", "suframa.R1"),
        ("12345678A", "suframa.R1"),
        ("20.012.345-9", "suframa.R2"),
        ("200 123 459", "suframa.R2"),
        ("2001234\n59", "suframa.R2"),
        ("0" * 300, "suframa.R1"),
        (cast("str", None), "suframa.R1"),
        (cast("str", 12_345_678), "suframa.R1"),
    ],
)
def test_format_and_parse_raise_invalid_input_naming_the_rule_broken(value: str, rule: str) -> None:
    """A bad value raises invalid_input and names the rule it breaks (C-ERR-3)."""
    for fn in (suframa.format, suframa.parse):
        with pytest.raises(BrasilInterfaceError) as caught:
            fn(value)
        assert caught.value.kind == ErrorKind.INVALID_INPUT
        assert caught.value.function == f"suframa.{fn.__name__}"
        assert caught.value.rule == rule


def test_generate_gives_values_that_pass_is_valid() -> None:
    """Generated values have nine digits, no 00 prefix, and a right check digit (R8)."""
    for _ in range(200):
        v = suframa.generate()
        assert re.fullmatch(r"[0-9]{9}", v)
        assert not v.startswith("00")
        assert suframa.is_valid(v)
