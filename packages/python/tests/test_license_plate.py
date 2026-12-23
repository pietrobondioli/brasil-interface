# Copyright 2023-2026 Pietro Bondioli
"""Vehicle plate, Mercosul and old format (licensePlate.R1 to licensePlate.R13)."""

import re
from collections.abc import Callable
from typing import Literal, cast

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, license_plate
from brasil_interface.license_plate import LicensePlateFormat


def test_is_valid_accepts_both_formats() -> None:
    """Mercosul and old plates pass, with separators and lower case (R2, R3, R4 to R6)."""
    assert license_plate.is_valid("ABC1D23")
    assert license_plate.is_valid("ABC1234")
    assert license_plate.is_valid("ABC-1234")
    assert license_plate.is_valid(" ABC 1D23 ")
    assert license_plate.is_valid("abc1d23")


@pytest.mark.parametrize(
    "value",
    ["", "ABC1DE3", "AB1C234", "ABC123", "ABC12345", "ABC/1234", "ABC1\u00c723", "ABC\u0661D23"],
)
def test_is_valid_rejects_the_wrong_shape(value: str) -> None:
    """Wrong positions, length, separators and non-ASCII digits are false (R1 to R5, C-NORM-4)."""
    assert not license_plate.is_valid(value)


def test_is_valid_is_false_for_a_value_that_is_not_text() -> None:
    """A non-string is not a value: false (C-NORM-1)."""
    assert not license_plate.is_valid(cast("str", None))


def test_format_applies_the_mask_of_each_format() -> None:
    """Old plates get AAA-1111, Mercosul plates AAA1A11, both upper case (R3, R8)."""
    assert license_plate.format("ABC1234") == "ABC-1234"
    assert license_plate.format("ABC-1234") == "ABC-1234"
    assert license_plate.format("abc1d23") == "ABC1D23"
    assert license_plate.format("ABC1D23") == "ABC1D23"


@pytest.mark.parametrize(
    ("value", "rule"),
    [
        ("", "licensePlate.R1"),
        ("ABC123", "licensePlate.R1"),
        ("ABC12345", "licensePlate.R1"),
        ("ABC/1234", "licensePlate.R2"),
        ("ABC1\u00c723", "licensePlate.R3"),
        ("ABC1DE3", "licensePlate.R4"),
        ("ABC12X4", "licensePlate.R4"),
        ("ABC1\u00c7/23", "licensePlate.R2"),
        (cast("str", None), "licensePlate.R1"),
        ("A" * 300, "licensePlate.R1"),
    ],
)
def test_format_raises_invalid_input_naming_the_rule_broken(value: str, rule: str) -> None:
    """A bad plate raises invalid_input and names the rule it breaks (C-ERR-3)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        license_plate.format(value)
    assert caught.value.kind == ErrorKind.INVALID_INPUT
    assert caught.value.function == "licensePlate.format"
    assert caught.value.rule == rule


def test_get_format_tells_the_format() -> None:
    """A valid plate gives its format as a record (R9)."""
    assert license_plate.get_format("ABC1D23") == LicensePlateFormat(format="mercosul")
    assert license_plate.get_format("ABC-1234") == LicensePlateFormat(format="legacy")


def test_get_format_raises_invalid_input_for_an_invalid_plate() -> None:
    """An invalid plate has no format: invalid_input (C-SIG-6)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        license_plate.get_format("ABC123")
    assert caught.value.kind == ErrorKind.INVALID_INPUT
    assert caught.value.function == "licensePlate.getFormat"


def test_convert_turns_the_second_digit_into_a_letter() -> None:
    """Old plates become Mercosul: 0 to A, 2 to C, 9 to J at position 5 (R10)."""
    assert license_plate.convert_to_mercosul("ABC1234") == "ABC1C34"
    assert license_plate.convert_to_mercosul("ABC1034") == "ABC1A34"
    assert license_plate.convert_to_mercosul("ABC1934") == "ABC1J34"
    assert license_plate.convert_to_mercosul("abc-1234") == "ABC1C34"


def test_convert_leaves_a_mercosul_plate_alone() -> None:
    """A Mercosul plate comes back in canonical form (R11)."""
    assert license_plate.convert_to_mercosul("abc1d23") == "ABC1D23"


@pytest.mark.parametrize(
    ("value", "rule"),
    [("", "licensePlate.R1"), ("ABC123", "licensePlate.R1"), ("ABC1DE3", "licensePlate.R4")],
)
def test_convert_raises_invalid_input_naming_the_rule_broken(value: str, rule: str) -> None:
    """A value outside both formats raises invalid_input and names its rule (R12)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        license_plate.convert_to_mercosul(value)
    assert caught.value.kind == ErrorKind.INVALID_INPUT
    assert caught.value.function == "licensePlate.convertToMercosul"
    assert caught.value.rule == rule


def test_generate_defaults_to_mercosul() -> None:
    """Default generation gives a valid Mercosul plate in canonical form (R4, R13)."""
    for _ in range(50):
        value = license_plate.generate()
        assert re.fullmatch(r"[A-Z]{3}[0-9][A-Z][0-9]{2}", value)
        assert license_plate.is_valid(value)


def test_generate_legacy_is_the_old_shape() -> None:
    """Generating with plateFormat legacy gives AAAA1111 plates, valid and old (R5, R13)."""
    for _ in range(50):
        value = license_plate.generate(plate_format="legacy")
        assert re.fullmatch(r"[A-Z]{3}[0-9]{4}", value)
        assert license_plate.get_format(value).format == "legacy"


def test_generate_formatted_applies_the_mask_of_the_format() -> None:
    """With formatted true, legacy gives AAA-1111 and Mercosul gives AAA1A11 (R8)."""
    legacy = license_plate.generate(formatted=True, plate_format="legacy")
    assert re.fullmatch(r"[A-Z]{3}-[0-9]{4}", legacy)
    assert re.fullmatch(r"[A-Z]{3}[0-9][A-Z][0-9]{2}", license_plate.generate(formatted=True))


def test_generate_takes_the_drawn_characters(draws: Callable[[str], None]) -> None:
    """Each position takes one uniform draw from its class, in order."""
    draws("ABC1D23")
    assert license_plate.generate() == "ABC1D23"
    draws("ABC1234")
    assert license_plate.generate(formatted=True, plate_format="legacy") == "ABC-1234"


def test_generate_rejects_an_unknown_plate_format() -> None:
    """An unknown plateFormat is invalid_argument naming the option (C-OPT-2)."""
    bad = cast("Literal['mercosul', 'legacy']", "mercosu")
    with pytest.raises(BrasilInterfaceError) as caught:
        license_plate.generate(plate_format=bad)
    assert caught.value.kind == ErrorKind.INVALID_ARGUMENT
    assert caught.value.function == "licensePlate.generate"
    assert caught.value.field == "plateFormat"
    assert caught.value.rule == "C-OPT-2"


def test_generate_rejects_a_formatted_that_is_not_a_bool() -> None:
    """A bad formatted is invalid_argument naming the option (C-OPT-2)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        license_plate.generate(formatted=cast("bool", "yes"))
    assert caught.value.kind == ErrorKind.INVALID_ARGUMENT
    assert caught.value.field == "formatted"
    assert caught.value.rule == "C-OPT-2"


def test_parse_gives_the_canonical_form_with_no_mask() -> None:
    """R14: parse returns the 7-character uppercase form, an old plate with no dash."""
    assert license_plate.parse("abc-1d23") == "ABC1D23"
    assert license_plate.parse("ABC-1234") == "ABC1234"
    assert license_plate.parse(" abc 1234 ") == "ABC1234"


@pytest.mark.parametrize(
    ("value", "rule"),
    [
        ("ABC/1234", "licensePlate.R2"),
        ("ABC1\u00c723", "licensePlate.R3"),
        ("ABC123", "licensePlate.R1"),
        ("ABC1DE3", "licensePlate.R4"),
        ("ABC12X4", "licensePlate.R4"),
        ("ABC1\u00c7/23", "licensePlate.R2"),
        (cast("str", None), "licensePlate.R1"),
    ],
)
def test_parse_raises_invalid_input_naming_the_rule_broken(value: str, rule: str) -> None:
    """A bad plate raises invalid_input naming the rule it breaks (C-ERR-3)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        license_plate.parse(value)
    assert caught.value.kind == ErrorKind.INVALID_INPUT
    assert caught.value.function == "licensePlate.parse"
    assert caught.value.rule == rule
