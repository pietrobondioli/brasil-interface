# Copyright 2023-2026 Pietro Bondioli
"""Whole numbers in words (number.R1 to R11)."""

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, number


def test_writes_small_numbers_with_the_join_e() -> None:
    """Units, teens, tens, hundreds and the joins of number.R5 and R6."""
    assert number.convert_to_words("0") == "zero"
    assert number.convert_to_words("1") == "um"
    assert number.convert_to_words("19") == "dezenove"
    assert number.convert_to_words("20") == "vinte"
    assert number.convert_to_words("21") == "vinte e um"
    assert number.convert_to_words("100") == "cem"
    assert number.convert_to_words("101") == "cento e um"
    assert number.convert_to_words("999") == "novecentos e noventa e nove"


def test_writes_thousands_and_millions_and_billions() -> None:
    """Scale words and the join before the last class (number.R4, R6, R7)."""
    assert number.convert_to_words("1205") == "mil duzentos e cinco"
    assert number.convert_to_words("1000") == "mil"
    assert number.convert_to_words("1001") == "mil e um"
    assert number.convert_to_words("1100") == "mil e cem"
    assert number.convert_to_words("1101") == "mil cento e um"
    assert number.convert_to_words("1000000") == "um milhão"
    assert number.convert_to_words("2000000") == "dois milhões"
    assert number.convert_to_words("1000100") == "um milhão e cem"
    assert number.convert_to_words("1000000000") == "um bilhão"
    assert number.convert_to_words("2000000000") == "dois bilhões"
    assert number.convert_to_words("999999999999") == (
        "novecentos e noventa e nove bilhões novecentos e noventa e nove milhões "
        "novecentos e noventa e nove mil novecentos e noventa e nove"
    )


def test_fourteen_takes_either_spelling() -> None:
    """The default is quatorze, and catorze is the other spelling (number.R9)."""
    assert number.convert_to_words("14") == "quatorze"
    assert number.convert_to_words("14", fourteen="catorze") == "catorze"
    assert number.convert_to_words("214", fourteen="catorze") == "duzentos e catorze"


def test_feminine_turns_the_units_and_the_hundreds_feminine_before_mil() -> None:
    """The words for 1 and 2 and the hundreds turn feminine before mil, not before milhões (R8)."""
    assert number.convert_to_words("1", gender="feminine") == "uma"
    assert number.convert_to_words("2", gender="feminine") == "duas"
    assert number.convert_to_words("202", gender="feminine") == "duzentas e duas"
    assert number.convert_to_words("2000", gender="feminine") == "duas mil"
    assert number.convert_to_words("2000000", gender="feminine") == "dois milhões"
    assert number.convert_to_words("3", gender="feminine") == "três"


def test_strips_spaces_and_leading_zeros() -> None:
    """The value is trimmed, and zeros before the first digit do not count (number.R1, R10)."""
    assert number.convert_to_words("  007  ") == "sete"
    assert number.convert_to_words("000") == "zero"


def test_rejects_a_value_that_is_not_digits() -> None:
    """Non-digits, a sign, an inner space or a non-string are invalid_input under number.R1."""
    for value in ["", "   ", "1 2", "1,5", "-1", "1a", 12, None]:
        with pytest.raises(BrasilInterfaceError) as caught:
            number.convert_to_words(value)  # type: ignore[arg-type]
        assert caught.value.kind == ErrorKind.INVALID_INPUT
        assert caught.value.rule == "number.R1"


def test_rejects_a_value_over_the_cap() -> None:
    """A string over 256 code points is invalid_input under number.R2, counted before the trim."""
    with pytest.raises(BrasilInterfaceError) as caught:
        number.convert_to_words("1" * 257)
    assert caught.value.kind == ErrorKind.INVALID_INPUT
    assert caught.value.rule == "number.R2"


def test_rejects_ten_to_the_twelfth_and_more() -> None:
    """A value of 10^12 or more is out_of_range under number.R10."""
    with pytest.raises(BrasilInterfaceError) as caught:
        number.convert_to_words("1000000000000")
    assert caught.value.kind == ErrorKind.OUT_OF_RANGE
    assert caught.value.rule == "number.R10"


def test_rejects_a_wrong_option_before_the_value() -> None:
    """An option outside its enum is invalid_argument, checked before the value (C-OPT-2)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        number.convert_to_words("x", gender="neuter")  # type: ignore[arg-type]
    assert caught.value.kind == ErrorKind.INVALID_ARGUMENT
    assert caught.value.field == "gender"
    with pytest.raises(BrasilInterfaceError) as caught:
        number.convert_to_words("1", fourteen="treze")  # type: ignore[arg-type]
    assert caught.value.kind == ErrorKind.INVALID_ARGUMENT
    assert caught.value.field == "fourteen"


@pytest.mark.parametrize(
    ("value", "words"),
    [
        ("1", "um"),
        ("2", "dois"),
        ("3", "três"),
        ("4", "quatro"),
        ("5", "cinco"),
        ("6", "seis"),
        ("7", "sete"),
        ("8", "oito"),
        ("9", "nove"),
        ("10", "dez"),
        ("11", "onze"),
        ("12", "doze"),
        ("13", "treze"),
        ("14", "quatorze"),
        ("15", "quinze"),
        ("16", "dezesseis"),
        ("17", "dezessete"),
        ("18", "dezoito"),
        ("19", "dezenove"),
    ],
)
def test_one_to_nineteen_have_their_own_words(value: str, words: str) -> None:
    """Units and teens have one word each; 14 is quatorze by default (number.R5, R9)."""
    assert number.convert_to_words(value) == words


@pytest.mark.parametrize(
    ("value", "words"),
    [
        ("20", "vinte"),
        ("30", "trinta"),
        ("40", "quarenta"),
        ("50", "cinquenta"),
        ("60", "sessenta"),
        ("70", "setenta"),
        ("80", "oitenta"),
        ("90", "noventa"),
        ("21", "vinte e um"),
        ("99", "noventa e nove"),
    ],
)
def test_tens_and_tens_with_a_unit_join_with_e(value: str, words: str) -> None:
    """Tens are their own words, joined to a unit with `e` (number.R5)."""
    assert number.convert_to_words(value) == words


@pytest.mark.parametrize(
    ("value", "words"),
    [
        ("100", "cem"),
        ("101", "cento e um"),
        ("110", "cento e dez"),
        ("120", "cento e vinte"),
        ("157", "cento e cinquenta e sete"),
        ("200", "duzentos"),
        ("300", "trezentos"),
        ("400", "quatrocentos"),
        ("500", "quinhentos"),
        ("600", "seiscentos"),
        ("700", "setecentos"),
        ("800", "oitocentos"),
        ("900", "novecentos"),
        ("999", "novecentos e noventa e nove"),
    ],
)
def test_hundreds_use_cem_for_exactly_100_and_cento_before_a_smaller_part(
    value: str,
    words: str,
) -> None:
    """`cem` alone, `cento` before a ten or unit, and each round hundred has its own word.

    (number.R5).
    """
    assert number.convert_to_words(value) == words


@pytest.mark.parametrize(
    ("value", "words"),
    [
        ("1000", "mil"),
        ("1001", "mil e um"),
        ("1005", "mil e cinco"),
        ("1100", "mil e cem"),
        ("1200", "mil e duzentos"),
        ("1230", "mil duzentos e trinta"),
        ("1500", "mil e quinhentos"),
        ("2000", "dois mil"),
        ("2001", "dois mil e um"),
        ("10000", "dez mil"),
        ("100000", "cem mil"),
        ("100100", "cem mil e cem"),
        ("101000", "cento e um mil"),
    ],
)
def test_thousands_join_the_next_class_with_e_only_before_a_round_or_small_last_class(
    value: str,
    words: str,
) -> None:
    """Between classes `e` only before a last class below 100 or a round hundred (number.R6).

    "mil" never takes "um" before it.
    """
    assert number.convert_to_words(value) == words


@pytest.mark.parametrize(
    ("value", "words"),
    [
        ("1000000", "um milhão"),
        ("2000000", "dois milhões"),
        ("1000001", "um milhão e um"),
        ("2000100", "dois milhões e cem"),
        ("1500000", "um milhão e quinhentos mil"),
        ("1230000", "um milhão duzentos e trinta mil"),
        ("1000000000", "um bilhão"),
        ("3000000000", "três bilhões"),
        ("3800000000", "três bilhões e oitocentos milhões"),
        ("1000000001", "um bilhão e um"),
    ],
)
def test_milhao_and_bilhao_are_scales_with_plural_by_class_value(value: str, words: str) -> None:
    """`um` stays before milhão and bilhão; the plural follows the class value (number.R6, R7)."""
    assert number.convert_to_words(value) == words


def test_the_largest_value_below_ten_to_the_twelfth_is_written_in_full() -> None:
    """999 bilhões ... 999 is written with spaces between classes (number.R6, R10)."""
    assert number.convert_to_words("999999999999") == (
        "novecentos e noventa e nove bilhões novecentos e noventa e nove milhões "
        "novecentos e noventa e nove mil novecentos e noventa e nove"
    )


@pytest.mark.parametrize(
    ("value", "words"),
    [
        ("1", "uma"),
        ("2", "duas"),
        ("21", "vinte e uma"),
        ("22", "vinte e duas"),
        ("12", "doze"),
        ("200", "duzentas"),
        ("1000", "mil"),
        ("2000", "duas mil"),
        ("200000", "duzentas mil"),
        ("201000", "duzentas e uma mil"),
        ("1000000", "um milhão"),
        ("2000000000", "dois bilhões"),
        ("1000002", "um milhão e duas"),
    ],
)
def test_feminine_changes_um_dois_and_the_hundreds_in_the_units_and_mil_classes_only(
    value: str,
    words: str,
) -> None:
    """Feminine turns um and dois and the hundreds feminine in units and mil; milhão and.

    bilhão stay masculine (number.R8).
    """
    assert number.convert_to_words(value, gender="feminine") == words


@pytest.mark.parametrize(
    ("value", "fourteen", "words"),
    [
        ("14", "catorze", "catorze"),
        ("114", "catorze", "cento e catorze"),
        ("1014", "catorze", "mil e catorze"),
        ("114", "quatorze", "cento e quatorze"),
    ],
)
def test_fourteen_takes_the_chosen_spelling_in_every_class(
    value: str,
    fourteen: str,
    words: str,
) -> None:
    """The option changes 14 wherever it is written (number.R9)."""
    assert number.convert_to_words(value, fourteen=fourteen) == words  # type: ignore[arg-type]


def test_a_value_longer_than_the_cap_is_invalid_input_before_any_other_work() -> None:
    """More than 256 characters is invalid_input (number.R2, C-NORM-8)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        number.convert_to_words("1" * 257)
    assert caught.value.kind == ErrorKind.INVALID_INPUT
    assert caught.value.rule == "number.R2"


def test_zero_in_any_form_is_zero() -> None:
    """Zero and any run of zeros, with spaces around, is "zero" (number.R1, R3)."""
    assert number.convert_to_words("0") == "zero"
    assert number.convert_to_words("000") == "zero"
    assert number.convert_to_words("  0 ") == "zero"


def test_an_unknown_gender_is_an_argument_error_on_the_gender_field() -> None:
    """Only masculine and feminine are allowed for gender (number.R8, C-OPT-2)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        number.convert_to_words("1", gender="neuter")  # type: ignore[arg-type]
    assert caught.value.kind == ErrorKind.INVALID_ARGUMENT
    assert caught.value.field == "gender"
