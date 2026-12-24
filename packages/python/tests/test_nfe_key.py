# Copyright 2023-2026 Pietro Bondioli
"""NF-e access key (nfeKey.R1 to nfeKey.R9)."""

from typing import cast

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, nfe_key
from brasil_interface.nfe_key import NfeKeyInfo

NUMERIC = "35260747300005000101550010000000011000000013"
ALNUM_CNPJ = "35260712ABC34501DE35550010000000011100000008"
CPF_ISSUER = "35260700060000000060550010000000011100000309"
WRONG_DIGIT = "35260747300005000101550010000000011000000014"


def test_is_valid_checks_the_shape_and_the_check_digit() -> None:
    """Forty-four characters after trim and separators, the layout (R4) and the check digit (R5)."""
    assert nfe_key.is_valid(NUMERIC)
    assert nfe_key.is_valid(ALNUM_CNPJ)
    assert nfe_key.is_valid(CPF_ISSUER)
    assert nfe_key.is_valid(ALNUM_CNPJ.lower())
    assert nfe_key.is_valid(" 3526 0747 3000 0500 0101 5500 1000 0000 0110 0000 0013 ")
    assert not nfe_key.is_valid(WRONG_DIGIT)
    assert not nfe_key.is_valid("3526074730000500010155001000000001100000001")
    assert not nfe_key.is_valid("3526-0747300005000101550010000000011000000013")
    assert not nfe_key.is_valid("A5260747300005000101550010000000011000000013")


def test_is_valid_never_raises_for_a_value_that_is_not_text() -> None:
    """A non-string is not a value: the predicate answers false (C-NORM-1)."""
    assert not nfe_key.is_valid(cast("str", None))
    assert not nfe_key.is_valid(cast("str", 35260747300005000101550010000000011000000013))


def test_is_valid_is_false_over_the_length_cap() -> None:
    """A raw value over 256 code points is false, even with a valid key inside (C-NORM-8)."""
    assert not nfe_key.is_valid(NUMERIC + " " * 250)


def test_format_groups_by_four_without_checking_the_check_digit() -> None:
    """Format gives groups of four separated by spaces (R8), and shows a wrong digit as it is."""
    assert nfe_key.format(NUMERIC) == "3526 0747 3000 0500 0101 5500 1000 0000 0110 0000 0013"
    assert nfe_key.format(ALNUM_CNPJ) == "3526 0712 ABC3 4501 DE35 5500 1000 0000 0111 0000 0008"
    assert nfe_key.format(WRONG_DIGIT) == "3526 0747 3000 0500 0101 5500 1000 0000 0110 0000 0014"


def test_parse_returns_the_canonical_form_without_checking_the_check_digit() -> None:
    """Parse gives the 44 upper-case characters (R9), even for a wrong check digit."""
    assert nfe_key.parse("3526 0747 3000 0500 0101 5500 1000 0000 0110 0000 0013") == NUMERIC
    assert nfe_key.parse(ALNUM_CNPJ.lower()) == ALNUM_CNPJ
    assert nfe_key.parse(WRONG_DIGIT) == WRONG_DIGIT


def test_get_info_reads_the_fields_with_the_year_read_as_20aa() -> None:
    """Each field comes from its positions (R6), and yearMonth reads AAMM as 20AA-MM (R7)."""
    assert nfe_key.get_info(NUMERIC) == NfeKeyInfo(
        uf="35",
        year_month="2026-07",
        issuer="47300005000101",
        model="55",
        series="001",
        number="000000001",
        emission_type="1",
        numeric_code="00000001",
        check_digit="3",
    )
    info = nfe_key.get_info(ALNUM_CNPJ)
    assert info.issuer == "12ABC34501DE35"
    assert info.numeric_code == "10000000"
    assert info.check_digit == "8"


def test_get_info_raises_invalid_check_digit_and_never_returns_partial_info() -> None:
    """A wrong check digit gives invalid_check_digit naming nfeKey.R5."""
    with pytest.raises(BrasilInterfaceError) as caught:
        nfe_key.get_info(WRONG_DIGIT)
    assert caught.value.kind == ErrorKind.INVALID_CHECK_DIGIT
    assert caught.value.function == "nfeKey.getInfo"
    assert caught.value.rule == "nfeKey.R5"


@pytest.mark.parametrize(
    ("value", "rule"),
    [
        ("", "nfeKey.R1"),
        ("   ", "nfeKey.R1"),
        ("1" * 43, "nfeKey.R1"),
        ("1" * 45, "nfeKey.R1"),
        ("0" * 300, "nfeKey.R1"),
        (cast("str", None), "nfeKey.R1"),
        (cast("str", 1), "nfeKey.R1"),
        ("3526-0747300005000101550010000000011000000013", "nfeKey.R2"),
        ("3526\u00a00747300005000101550010000000011000000013", "nfeKey.R2"),
        ("A5260747300005000101550010000000011000000013", "nfeKey.R4"),
        ("3526074730000500010155001000000001100000001\u00e9", "nfeKey.R2"),
        ("\uff135260747300005000101550010000000011000000013", "nfeKey.R2"),
    ],
)
def test_bad_values_raise_invalid_input_naming_the_rule_broken(value: str, rule: str) -> None:
    """Each wrong shape names its rule: R1 length, R2 symbol, R4 misplaced character."""
    calls = [
        (nfe_key.format, "nfeKey.format"),
        (nfe_key.parse, "nfeKey.parse"),
        (nfe_key.get_info, "nfeKey.getInfo"),
    ]
    for call, fn in calls:
        with pytest.raises(BrasilInterfaceError) as caught:
            call(value)
        assert caught.value.kind == ErrorKind.INVALID_INPUT
        assert caught.value.function == fn
        assert caught.value.rule == rule
