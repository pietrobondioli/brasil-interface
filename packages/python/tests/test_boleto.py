# Copyright 2023-2026 Pietro Bondioli
"""Boleto barcode, payment line, get_info and generate (boleto.R1 to R26)."""

from collections.abc import Callable

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, boleto
from brasil_interface.boleto import BoletoInfo

# Bancario barcode: bank 001, currency 9, factor 1666 (due 2026-12-20), value 123.45.
BANK_BARCODE = "00199166600000123451234567890123456789012345"
BANK_LINE = "00191.23454 67890.123457 67890.123457 9 16660000012345"
# Bancario with factor 0000 (no due date), with factor 0500 (under 1000), and bank 988.
FACTOR_0000 = "00194000000000123451234567890123456789012345"
FACTOR_0500 = "00192050000000123451234567890123456789012345"
BANK_988 = "98806166600000000000000000000000000000000000"
# Factor 1000 is 2025-02-22, factor 9999 is 2049-10-13 when no asOf is given (boleto.R13, R19).
FACTOR_1000 = "00193100000000001000000000000000000000000000"
FACTOR_9999 = "00198999900000001000000000000000000000000000"
# Factor 6756 gives a date after 9999-12-31 when asOf is 9999-12-31.
FACTOR_6756 = "00198675600000001000000000000000000000000000"
# Arrecadacao, identifier 8 (module 11), segment 6 (company 8 digits), value 143.59.
ARREC_8 = "86800000001435912345678123456789012345678901"
ARREC_8_LINE = "86800000001-9 43591234567-3 81234567890-1 12345678901-0"
# Arrecadacao, identifier 7 (module 10), segment 4, reference 00000001234.
ARREC_7_REF = "84790000000123402401234567890123456789012345"
ARREC_7_LINE = "84790000000-5 12340240123-6 45678901234-5 56789012345-6"
# The printed arrecadacao example of the spec (R25): value 143.59, segment 4, identifier 6.
PRINTED_ARREC = "84670000001435900240200240500024384221010811"
PRINTED_ARREC_LINE = "84670000001-7 43590024020-9 02405000243-5 84221010811-9"
# Generated barcode scripted through `draws`: bank 166, currency 9, factor starting 5.
GENERATED = "16691500000000000000000000000000000000000000"
GENERATED_LINE = "16690.00000 00000.000000 00000.000000 1 50000000000000"


def _error_of(call: Callable[[], object]) -> BrasilInterfaceError:
    with pytest.raises(BrasilInterfaceError) as caught:
        call()
    return caught.value


def test_bank_barcode_and_its_line_read_the_same_fields() -> None:
    """A 44-digit barcode and its 47-digit line are valid and give the same fields (boleto.R3,.

    R6, R16).
    """
    expected = BoletoInfo(
        type="bancario",
        bank_code="001",
        currency="9",
        due_date="2026-12-20",
        amount="123.45",
        free_field="1234567890123456789012345",
        segment=None,
        value_type=None,
        reference=None,
        company_id=None,
    )
    assert boleto.is_valid(BANK_BARCODE)
    assert boleto.is_valid(BANK_LINE)
    assert boleto.get_info(BANK_BARCODE) == expected
    assert boleto.get_info(BANK_LINE) == expected


def test_a_wrong_dac_of_a_bank_barcode_is_an_invalid_check_digit() -> None:
    """Position 5 must be the mod 11 DAC of the rest (boleto.R4, R14)."""
    wrong = "00191" + BANK_BARCODE[5:]
    assert not boleto.is_valid(wrong)
    error = _error_of(lambda: boleto.get_info(wrong))
    assert error.kind == ErrorKind.INVALID_CHECK_DIGIT
    assert error.rule == "boleto.R14"


@pytest.mark.parametrize(
    "line",
    [
        # Field 2 check digit (mod 10) changed from 7 to 8.
        "00191.23454 67890.123458 67890.123457 9 16660000012345",
        # Field 4, the DAC, changed from 9 to 8 (boleto.R6).
        "00191.23454 67890.123457 67890.123457 8 16660000012345",
    ],
)
def test_a_bank_line_with_a_wrong_field_check_digit_is_not_valid(line: str) -> None:
    """Each of fields 1 to 3 ends in a mod 10 digit, and field 4 must be the DAC (boleto.R5, R6)."""
    assert not boleto.is_valid(line)


def test_factor_0000_gives_no_due_date_but_as_of_is_still_checked() -> None:
    """Factor 0000 has no due date; an invalid asOf still raises (boleto.R18, R23)."""
    assert boleto.is_valid(FACTOR_0000)
    assert boleto.get_info(FACTOR_0000).due_date is None
    error = _error_of(lambda: boleto.get_info(FACTOR_0000, as_of="2026-02-30"))
    assert error.kind == ErrorKind.INVALID_ARGUMENT
    assert error.field == "asOf"
    assert error.rule == "boleto.R23"


def test_factor_under_1000_is_invalid_input_even_with_valid_check_digits() -> None:
    """Factors 0001 to 0999 are not in the formula (boleto.R20).

    isValid does not read the factor (R12).
    """
    assert boleto.is_valid(FACTOR_0500)
    error = _error_of(lambda: boleto.get_info(FACTOR_0500))
    assert error.kind == ErrorKind.INVALID_INPUT
    assert error.rule == "boleto.R20"


@pytest.mark.parametrize(
    ("barcode", "due"),
    [
        (FACTOR_1000, "2025-02-22"),
        (BANK_BARCODE, "2026-12-20"),
        (FACTOR_9999, "2049-10-13"),
    ],
)
def test_due_date_without_as_of_is_in_the_last_cycle_from_2025_02_22(
    barcode: str,
    due: str,
) -> None:
    """With no asOf, the factor is read in [2025-02-22, +9000 days) (boleto.R13, R19)."""
    assert boleto.get_info(barcode).due_date == due


@pytest.mark.parametrize(
    ("as_of", "due"),
    [
        ("2014-08-25", "2026-12-20"),
        ("2039-04-15", "2026-12-20"),
        ("2039-04-16", "2051-08-11"),
        ("2050-01-01", "2051-08-11"),
    ],
)
def test_as_of_picks_the_due_date_in_the_window_of_4500_days_either_side(
    as_of: str,
    due: str,
) -> None:
    """The window is (asOf - 4500 days, asOf + 4500 days]: the top day is in, the bottom day.

    is out (boleto.R19).
    """
    assert boleto.get_info(BANK_BARCODE, as_of=as_of).due_date == due


def test_due_date_past_9999_is_out_of_range_for_as_of() -> None:
    """A due date that falls after 9999-12-31 is invalid_argument on asOf (boleto.R19)."""
    error = _error_of(lambda: boleto.get_info(FACTOR_6756, as_of="9999-12-31"))
    assert error.kind == ErrorKind.INVALID_ARGUMENT
    assert error.field == "asOf"
    assert error.rule == "boleto.R19"


@pytest.mark.parametrize("as_of", ["2026-02-30", "2026-2-3", "not a date"])
def test_as_of_must_be_an_existing_iso_date(as_of: str) -> None:
    """A date that does not exist or has the wrong form is invalid_argument (boleto.R23)."""
    error = _error_of(lambda: boleto.get_info(BANK_BARCODE, as_of=as_of))
    assert error.kind == ErrorKind.INVALID_ARGUMENT
    assert error.field == "asOf"
    assert error.rule == "boleto.R23"


def test_bank_988_is_valid_but_its_fields_are_unsupported() -> None:
    """Situacao 2 (bank 988) checks the same way (boleto.R12) but get_info is unsupported.

    (boleto.R17).
    """
    assert boleto.is_valid(BANK_988)
    error = _error_of(lambda: boleto.get_info(BANK_988))
    assert error.kind == ErrorKind.UNSUPPORTED
    assert error.rule == "boleto.R17"


def test_arrecadacao_identifier_8_reads_the_amount_and_the_8_digit_company_of_segment_6() -> None:
    """Identifier 8 gives an amount; segment 6 has an 8 digit company and a 21 digit free.

    field (boleto.R21, R22).
    """
    assert boleto.is_valid(ARREC_8)
    assert boleto.is_valid(ARREC_8_LINE)
    assert boleto.get_info(ARREC_8) == BoletoInfo(
        type="arrecadacao",
        bank_code=None,
        currency=None,
        due_date=None,
        amount="143.59",
        free_field="123456789012345678901",
        segment="6",
        value_type="8",
        reference=None,
        company_id="12345678",
    )


def test_arrecadacao_identifier_7_reads_a_reference_not_an_amount() -> None:
    """Identifier 7 is a reference: the raw digits, with no amount (boleto.R21)."""
    info = boleto.get_info(ARREC_7_REF)
    assert info.amount is None
    assert info.reference == "00000001234"
    assert info.segment == "4"
    assert info.value_type == "7"
    assert info.company_id == "0240"
    assert info.free_field == "1234567890123456789012345"


def test_printed_arrecadacao_example_of_the_spec_reads_segment_4_and_143_59() -> None:
    """The printed arrecadacao example (boleto.R22, R25) is valid and reads its value and.

    company.
    """
    assert boleto.is_valid(PRINTED_ARREC)
    assert boleto.is_valid(PRINTED_ARREC_LINE)
    info = boleto.get_info(PRINTED_ARREC_LINE)
    assert info.amount == "143.59"
    assert info.segment == "4"
    assert info.value_type == "6"
    assert info.company_id == "0024"
    assert info.free_field == "0200240500024384221010811"


@pytest.mark.parametrize(
    "value",
    [
        # Block 2 check digit changed from 9 to 8 (boleto.R10).
        "84670000001-7 43590024020-8 02405000243-5 84221010811-9",
        # General check digit at position 4 changed from 7 to 8 (boleto.R9).
        "84680000001-8 43590024020-9 02405000243-5 84221010811-9",
    ],
)
def test_an_arrecadacao_line_with_a_wrong_check_digit_is_not_valid(value: str) -> None:
    """Each arrecadacao block and the general digit are checked (boleto.R9, R10)."""
    assert not boleto.is_valid(value)


@pytest.mark.parametrize(
    ("value", "rule_kind"),
    [
        ("123", ErrorKind.INVALID_INPUT),
        ("8" + "0" * 46, ErrorKind.INVALID_INPUT),
        ("845" + "0" * 45, ErrorKind.INVALID_INPUT),
    ],
)
def test_get_info_rejects_a_wrong_shape_with_invalid_input(
    value: str,
    rule_kind: ErrorKind,
) -> None:
    """A wrong length, a 47-digit line starting with 8, or an identifier outside 6 to 9 is.

    invalid_input (boleto.R3, R8, R14).
    """
    error = _error_of(lambda: boleto.get_info(value))
    assert error.kind == rule_kind
    assert error.rule == "boleto.R14"


@pytest.mark.parametrize(
    "value",
    [
        BANK_BARCODE[:43],
        BANK_BARCODE + "0",
        "x" + BANK_BARCODE[1:],
        "\u0660" + BANK_BARCODE[1:],
        "8" + BANK_LINE.replace(" ", "").replace(".", "")[1:],
    ],
)
def test_is_valid_is_false_for_a_wrong_length_a_bad_character_or_a_line_starting_with_8(
    value: str,
) -> None:
    """Only 44 digits, 47 digits not starting with 8, or 48 digits are accepted; no letters.

    and no non-ASCII digits (boleto.R1, R2, R3).
    """
    assert not boleto.is_valid(value)


def test_separators_dot_dash_and_space_are_removed_at_any_position() -> None:
    """The separators are removed before validation, so the grouped form is the same value.

    (boleto.R2).
    """
    spaced = " ".join(BANK_BARCODE[i : i + 4] for i in range(0, 44, 4))
    dashed = "-".join(BANK_BARCODE[i : i + 11] for i in range(0, 44, 11))
    assert boleto.is_valid(spaced)
    assert boleto.is_valid(dashed)
    assert boleto.parse(spaced) == BANK_BARCODE
    assert boleto.parse(dashed) == BANK_BARCODE


def test_parse_gives_the_44_digit_barcode_and_does_not_check_digits() -> None:
    """Parse returns the barcode, never a line, and does not check the check digits (boleto.R15)."""
    wrong_dac = "00191" + BANK_BARCODE[5:]
    assert boleto.parse(wrong_dac) == wrong_dac
    for line in (BANK_LINE, PRINTED_ARREC_LINE):
        error = _error_of(lambda line=line: boleto.parse(line))
        assert error.kind == ErrorKind.INVALID_INPUT
        assert error.rule == "boleto.R15"


def test_format_masks_a_bank_barcode_into_the_digitable_line() -> None:
    """The 44-digit bancario barcode gives the 47-digit line in its masked form (boleto.R24,.

    R25).
    """
    assert boleto.format(BANK_BARCODE) == BANK_LINE
    assert boleto.format(GENERATED) == GENERATED_LINE


@pytest.mark.parametrize(
    ("barcode", "line"),
    [
        (PRINTED_ARREC, PRINTED_ARREC_LINE),
        (ARREC_8, ARREC_8_LINE),
        (ARREC_7_REF, ARREC_7_LINE),
    ],
)
def test_format_masks_an_arrecadacao_barcode_into_four_blocks_with_their_check_digits(
    barcode: str,
    line: str,
) -> None:
    """Each 11-digit block, a hyphen, its check digit, one space between blocks (boleto.R10,.

    R11, R25).
    """
    assert boleto.format(barcode) == line


def test_format_checks_the_shape_only_and_takes_no_47_or_48_digit_line() -> None:
    """A wrong check digit still formats (shape only, C-SIG-2).

    A 47-digit line raises (boleto.R15, R24).
    """
    wrong_dac = "00191" + BANK_BARCODE[5:]
    assert boleto.format(wrong_dac) == BANK_LINE.replace(" 9 1666", " 1 1666")
    error = _error_of(lambda: boleto.format(BANK_LINE))
    assert error.kind == ErrorKind.INVALID_INPUT
    assert error.rule == "boleto.R15"


def test_format_rejects_an_arrecadacao_identifier_outside_6_to_9() -> None:
    """Identifier 0 to 5 is invalid_input for format (boleto.R8)."""
    error = _error_of(lambda: boleto.format("845" + "0" * 41))
    assert error.kind == ErrorKind.INVALID_INPUT
    assert error.rule == "boleto.R8"


def test_generate_writes_a_bank_barcode_from_the_scripted_random_digits(
    draws: Callable[[str], None],
) -> None:
    """Bank 166, currency 9 and zeros come from the draws; the DAC is computed (boleto.R26)."""
    draws("1665" + "0" * 38)
    assert boleto.generate() == GENERATED
    draws("1665" + "0" * 38)
    assert boleto.generate(formatted=True) == GENERATED_LINE


def test_generate_gives_valid_bank_barcodes_with_currency_9_and_no_8_first() -> None:
    """The first digit is never 8 and the currency is 9, every time (boleto.R3, R26)."""
    for _ in range(200):
        barcode = boleto.generate()
        assert boleto.is_valid(barcode)
        assert barcode[0] != "8"
        assert barcode[3] == "9"


def test_generated_values_pass_is_valid_and_get_info() -> None:
    """Plain and formatted draws are valid, and get_info accepts each one."""
    for _ in range(200):
        barcode = boleto.generate()
        assert boleto.is_valid(barcode)
        boleto.get_info(barcode)

        line = boleto.generate(formatted=True)
        assert boleto.is_valid(line)
        boleto.get_info(line)
