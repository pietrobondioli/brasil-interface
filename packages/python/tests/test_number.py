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
