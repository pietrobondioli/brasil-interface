# Copyright 2023-2026 Pietro Bondioli
"""Parsing the display amount to the canonical one (currency.R20 to R23)."""

from typing import Any, cast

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


@pytest.mark.parametrize(
    ("value", "shown"),
    [
        ("100", "R$ 100,00"),
        ("3.41", "R$ 3,41"),
        ("34.33", "R$ 34,33"),
        ("157.87", "R$ 157,87"),
        ("0.5", "R$ 0,50"),
        ("1234.5", "R$ 1.234,50"),
        ("1000000", "R$ 1.000.000,00"),
        ("12345678.9", "R$ 12.345.678,90"),
        ("0100.00", "R$ 100,00"),
    ],
)
def test_format_writes_the_r_mask_with_dots_and_a_decimal_comma(value: str, shown: str) -> None:
    """Dots group every three digits, the comma has two digits, and the value keeps its cents.

    (currency.R3, R4, R19).
    """
    assert currency.format(value) == shown


@pytest.mark.parametrize("value", ["", ".50", "1,50", "-1", "1.234", "1234.567"])
def test_format_rejects_a_value_of_the_wrong_shape_as_invalid_input(value: str) -> None:
    """Empty, a comma, a sign, three decimals or no integer part is invalid_input.

    (currency.R1, R2, R19).
    """
    with pytest.raises(BrasilInterfaceError) as caught:
        currency.format(value)
    assert caught.value.kind == ErrorKind.INVALID_INPUT


@pytest.mark.parametrize(
    ("value", "words"),
    [
        ("100", "cem reais"),
        ("100.00", "cem reais"),
        ("157", "cento e cinquenta e sete reais"),
        ("1000", "mil reais"),
        ("1500", "mil e quinhentos reais"),
        ("2000", "dois mil reais"),
        ("200000", "duzentos mil reais"),
        ("100000", "cem mil reais"),
        ("1234.56", "mil duzentos e trinta e quatro reais e cinquenta e seis centavos"),
    ],
)
def test_convert_to_words_writes_reais_and_centavos_with_the_join_rules(
    value: str,
    words: str,
) -> None:
    """Reais in words, with the cem, mil and e rules; the centavos follow with `e`.

    (currency.R6, R7, R9 to R11, R18).
    """
    assert currency.convert_to_words(value) == words


@pytest.mark.parametrize(
    ("value", "words"),
    [
        ("0.50", "cinquenta centavos"),
        ("0.14", "quatorze centavos"),
        ("0.01", "um centavo"),
        ("1", "um real"),
        ("1.01", "um real e um centavo"),
    ],
)
def test_convert_to_words_uses_singular_real_and_centavo_and_no_integer_part(
    value: str,
    words: str,
) -> None:
    """Centavos alone have no reais part; 1 real and 1 centavo are singular (currency.R6, R8,.

    R13).
    """
    assert currency.convert_to_words(value) == words


@pytest.mark.parametrize(
    ("value", "words"),
    [
        ("1000000", "um milhão de reais"),
        ("2000000", "dois milhões de reais"),
        ("1000000.50", "um milhão de reais e cinquenta centavos"),
        ("3800000000", "três bilhões e oitocentos milhões de reais"),
        ("1000001", "um milhão e um reais"),
        ("1230000", "um milhão duzentos e trinta mil reais"),
    ],
)
def test_convert_to_words_puts_de_only_after_an_exact_scale(value: str, words: str) -> None:
    """`de` goes before reais only when the integer part ends at a milhão or bilhão.

    (currency.R11, R12).
    """
    assert currency.convert_to_words(value) == words


def test_convert_to_words_takes_catorze_as_the_spelling_of_14_in_every_class() -> None:
    """The default is quatorze; the option catorze changes 14 everywhere (currency.R13)."""
    assert currency.convert_to_words("14") == "quatorze reais"
    assert currency.convert_to_words("14", fourteen="catorze") == "catorze reais"
    assert currency.convert_to_words("114", fourteen="catorze") == "cento e catorze reais"
    assert currency.convert_to_words("1014", fourteen="catorze") == "mil e catorze reais"


def test_convert_to_words_writes_zero_as_zero_reais() -> None:
    """Zero is "zero reais" (currency.R15, DEC-87)."""
    assert currency.convert_to_words("0") == "zero reais"
    assert currency.convert_to_words("0.00") == "zero reais"


def test_convert_to_words_writes_the_largest_value_below_one_trillion() -> None:
    """999 bilhões down to 999 reais, with spaces between classes (currency.R11, R16)."""
    assert currency.convert_to_words("999999999999") == (
        "novecentos e noventa e nove bilhões novecentos e noventa e nove milhões "
        "novecentos e noventa e nove mil novecentos e noventa e nove reais"
    )


def test_convert_to_words_raises_out_of_range_from_one_trillion_and_centavos_do_not_count() -> None:
    """An integer part of one trillion or more is out_of_range; the centavos do not count.

    (currency.R16).
    """
    with pytest.raises(BrasilInterfaceError) as caught:
        currency.convert_to_words("1000000000000")
    assert caught.value.kind == ErrorKind.OUT_OF_RANGE
    assert caught.value.rule == "currency.R16"
    assert currency.convert_to_words("999999999999.99").endswith("reais e noventa e nove centavos")


@pytest.mark.parametrize("value", ["", "-12.30", "1.234", "1,50", "1" * 257])
def test_convert_to_words_rejects_a_bad_value_as_invalid_input(value: str) -> None:
    """Empty, a sign, a thousands dot, a decimal comma or over the cap is invalid_input.

    (currency.R2, R14).
    """
    with pytest.raises(BrasilInterfaceError) as caught:
        currency.convert_to_words(value)
    assert caught.value.kind == ErrorKind.INVALID_INPUT


def test_convert_to_words_rejects_an_unknown_fourteen_option_as_an_argument_error() -> None:
    """Only quatorze and catorze are allowed for the option (currency.R13, C-OPT-2)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        currency.convert_to_words("14", fourteen=cast("Any", "quartoze"))
    assert caught.value.kind == ErrorKind.INVALID_ARGUMENT
    assert caught.value.field == "fourteen"


@pytest.mark.parametrize(
    ("value", "canonical"),
    [
        ("0,50", "0.50"),
        ("0.100,00", "100.00"),
        ("12.345.678,90", "12345678.90"),
        ("R$ 100.000,00", "100000.00"),
        ("1234,56", "1234.56"),
        ("R$ 0,05", "0.05"),
    ],
)
def test_parse_reads_the_printed_forms_with_optional_dots_and_prefix(
    value: str,
    canonical: str,
) -> None:
    """Optional `R$ `, dots in threes, leading zeros and a comma without dots all parse.

    (currency.R20 to R22).
    """
    assert currency.parse(value) == canonical


@pytest.mark.parametrize("value", ["R$  1,00", "1.234,5", "1.234", "R$1,00"])
def test_parse_rejects_a_wrong_prefix_or_cents_count_as_invalid_input(value: str) -> None:
    """One space after R$, exactly two cents digits, and a comma are required (currency.R20)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        currency.parse(value)
    assert caught.value.kind == ErrorKind.INVALID_INPUT
    assert caught.value.rule == "currency.R20"
