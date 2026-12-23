# Copyright 2023-2026 Pietro Bondioli
"""Legal process (legalProcess.R1 to R9): check digits, the R5 alternatives, and errors."""

import re
from typing import cast

import pytest

from brasil_interface import legal_process
from brasil_interface.errors import BrasilInterfaceError, ErrorKind

PLAIN = re.compile(r"[0-9]{20}")
MASKED = re.compile(r"[0-9]{7}-[0-9]{2}\.[0-9]{4}\.[0-9]\.[0-9]{2}\.[0-9]{4}")


def test_a_value_that_is_not_a_string_is_not_valid() -> None:
    """A non-string value gives False, and never raises (C-SIG-1)."""
    assert legal_process.is_valid(cast("str", 12)) is False


@pytest.mark.parametrize(
    "value",
    [
        "0000073-01.2025.8.26.0000",
        "0000086-00.2025.8.26.0000",
        "0000060-99.2025.8.26.0000",
    ],
)
def test_the_alternative_check_digits_of_r5_are_valid(value: str) -> None:
    """R5: a remainder of 0, 1 or 96 also passes the literal mod 97 test (DEC-40)."""
    assert legal_process.is_valid(value) is True


def test_a_wrong_check_digit_is_not_valid() -> None:
    """R4: the literal mod 97 test fails for DD 00 when the remainder is not 1."""
    assert legal_process.is_valid("0122386-00.2025.1.00.0000") is False


def test_format_names_r1_for_a_wrong_length() -> None:
    """R1: 19 digits are invalid_input with rule legalProcess.R1."""
    with pytest.raises(BrasilInterfaceError) as caught:
        legal_process.format("0122386-69.2025.1.00.000")
    assert caught.value.kind is ErrorKind.INVALID_INPUT
    assert caught.value.function == "legalProcess.format"
    assert caught.value.rule == "legalProcess.R1"
    assert caught.value.message.startswith("legalProcess.format: ")


def test_format_of_a_non_string_is_r1() -> None:
    """A non-string is a shape error: invalid_input with R1."""
    with pytest.raises(BrasilInterfaceError) as caught:
        legal_process.format(cast("str", 12))
    assert caught.value.rule == "legalProcess.R1"


def test_format_masks_without_checking_the_check_digits() -> None:
    """R8: format gives the mask of any value of the right shape, even one with a wrong DD."""
    assert legal_process.format("01223866920251000000") == "0122386-69.2025.1.00.0000"
    assert legal_process.format("00001001520084030000") == "0000100-15.2008.4.03.0000"


def test_generate_passes_is_valid_in_both_forms() -> None:
    """Every generated number has 20 digits, passes isValid, and matches the mask when formatted."""
    for _ in range(100):
        plain = legal_process.generate()
        assert PLAIN.fullmatch(plain)
        assert legal_process.is_valid(plain)
        masked = legal_process.generate(formatted=True)
        assert MASKED.fullmatch(masked)
        assert legal_process.is_valid(masked)


def test_generate_rejects_a_non_bool_option() -> None:
    """C-OPT-2: formatted must be a bool, invalid_argument otherwise."""
    with pytest.raises(BrasilInterfaceError) as caught:
        legal_process.generate(formatted=cast("bool", "yes"))
    assert caught.value.kind is ErrorKind.INVALID_ARGUMENT
    assert caught.value.field == "formatted"


def test_parse_gives_the_twenty_digits_and_checks_the_shape_only() -> None:
    """The canonical form has no separators; the check digits are not read (R10)."""
    assert legal_process.parse("0122386-69.2025.1.00.0000") == "01223866920251000000"
    assert legal_process.parse("0122386-00.2025.1.00.0000") == "01223860020251000000"


def test_parse_shape_error_is_invalid_input() -> None:
    """A `/` is not a separator: invalid_input with legalProcess.R1 (R2)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        legal_process.parse("0122386/69.2025.1.00.0000")
    assert caught.value.kind is ErrorKind.INVALID_INPUT
    assert caught.value.function == "legalProcess.parse"
    assert caught.value.rule == "legalProcess.R1"


def test_get_info_splits_the_number_and_keeps_leading_zeros() -> None:
    """Sequence, check digits, year, segment, court and unit, all text (R11)."""
    assert legal_process.get_info("0000100-34.2008.9.21.0000") == legal_process.LegalProcessInfo(
        sequence="0000100",
        check_digits="34",
        year="2008",
        branch="9",
        court="21",
        unit="0000",
    )


def test_get_info_names_r4_for_a_wrong_check_digit() -> None:
    """A mod 97 that is not 1 is invalid_check_digit with legalProcess.R4 (R12)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        legal_process.get_info("0122386-00.2025.1.00.0000")
    assert caught.value.kind is ErrorKind.INVALID_CHECK_DIGIT
    assert caught.value.function == "legalProcess.getInfo"
    assert caught.value.rule == "legalProcess.R4"


def test_get_info_shape_error_is_invalid_input() -> None:
    """A wrong length is invalid_input with legalProcess.R1, before any check (R12)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        legal_process.get_info("0122386-69.2025.1.00.000")
    assert caught.value.kind is ErrorKind.INVALID_INPUT
    assert caught.value.rule == "legalProcess.R1"
