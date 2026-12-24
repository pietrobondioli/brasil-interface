# Copyright 2023-2026 Pietro Bondioli
"""NFS-e access key (nfseKey.R1 to nfseKey.R11)."""

from typing import cast

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, nfse_key
from brasil_interface.nfse_key import NfseKeyInfo

CNPJ = "35503082299999999000191000000000012326100000045674"
CNPJ_ALNUM = "35503082212ABC34501DE350000000000001260700001A1B23"
CPF = "355030821000600000000600000000000001260700001A1B22"
WRONG_DIGIT = "35503082299999999000191000000000012326100000045675"


def test_is_valid_checks_the_shape_the_federal_id_and_the_check_digit() -> None:
    """Fifty characters after trim and separators (R1 to R4), R5, and the check digit (R8)."""
    assert nfse_key.is_valid(CNPJ)
    assert nfse_key.is_valid(CNPJ_ALNUM)
    assert nfse_key.is_valid(CPF)
    assert nfse_key.is_valid(CNPJ_ALNUM.lower())
    assert nfse_key.is_valid("3550308 2299999999000 191000000000012326100000045674")
    assert nfse_key.is_valid("3550308229999999900019100000000001232610A000145678")
    assert not nfse_key.is_valid(WRONG_DIGIT)
    assert not nfse_key.is_valid("31062001251235800000112230000000173023019580208160")
    assert not nfse_key.is_valid("A5503082299999999000191000000000012326100000045674")


def test_is_valid_is_false_for_the_nfs_prefix_and_a_short_value() -> None:
    """The key has no NFS prefix, and it is not padded or cut (R1)."""
    assert not nfse_key.is_valid("NFS" + CNPJ)
    assert not nfse_key.is_valid(CNPJ[:49])


def test_is_valid_never_raises_for_a_value_that_is_not_text() -> None:
    """A non-string is not a value: the predicate answers false (C-NORM-1)."""
    assert not nfse_key.is_valid(cast("str", None))
    assert not nfse_key.is_valid(cast("str", 1))


def test_is_valid_is_false_over_the_length_cap() -> None:
    """A raw value over 256 code points is false, even with a valid key inside (C-NORM-8)."""
    assert not nfse_key.is_valid(CNPJ + " " * 250)


def test_federal_id_kind_one_needs_000_and_digits() -> None:
    """A CPF issuer has 000 at 10-12 and digits at 13-23 (R5); the other kinds need nothing more."""
    assert nfse_key.is_valid(CPF)
    assert not nfse_key.is_valid(CPF[:9] + "1" + CPF[10:])
    assert not nfse_key.is_valid(CPF[:12] + "A" + CPF[13:])
    assert not nfse_key.is_valid(CNPJ[:8] + "3" + CNPJ[9:])


def test_parse_returns_the_canonical_form_without_checking_the_check_digit() -> None:
    """Parse gives the 50 upper-case characters (R11), even for a wrong check digit."""
    assert nfse_key.parse("3550308 2299999999000 191000000000012326100000045674") == CNPJ
    assert nfse_key.parse(CNPJ_ALNUM.lower()) == CNPJ_ALNUM
    assert nfse_key.parse(WRONG_DIGIT) == WRONG_DIGIT


def test_get_info_reads_the_fields_with_the_year_read_as_20aa() -> None:
    """Each field comes from its positions (R9), and yearMonth reads AAMM as 20AA-MM (R10)."""
    assert nfse_key.get_info(CNPJ) == NfseKeyInfo(
        municipality_code="3550308",
        environment="2",
        federal_id_kind="2",
        federal_id="99999999000191",
        number="0000000000123",
        year_month="2026-10",
        series="00000",
        random_code="4567",
        check_digit="4",
    )
    info = nfse_key.get_info(CNPJ_ALNUM)
    assert info.federal_id == "12ABC34501DE35"
    assert info.series == "00001"
    assert info.random_code == "A1B2"


def test_get_info_raises_invalid_check_digit_and_never_returns_partial_info() -> None:
    """A wrong check digit gives invalid_check_digit naming nfseKey.R8."""
    with pytest.raises(BrasilInterfaceError) as caught:
        nfse_key.get_info(WRONG_DIGIT)
    assert caught.value.kind == ErrorKind.INVALID_CHECK_DIGIT
    assert caught.value.function == "nfseKey.getInfo"
    assert caught.value.rule == "nfseKey.R8"


@pytest.mark.parametrize(
    ("value", "rule"),
    [
        ("", "nfseKey.R1"),
        ("   ", "nfseKey.R1"),
        ("1" * 49, "nfseKey.R1"),
        ("1" * 51, "nfseKey.R1"),
        ("0" * 300, "nfseKey.R1"),
        ("NFS" + CNPJ, "nfseKey.R1"),
        (cast("str", None), "nfseKey.R1"),
        (cast("str", 1), "nfseKey.R1"),
        ("3550308-2299999999000191000000000012326100000045674", "nfseKey.R2"),
        ("A5503082299999999000191000000000012326100000045674", "nfseKey.R4"),
        ("3550308229999999900019100000000001232610000004567\u00e9", "nfseKey.R2"),
        ("\uff135503082299999999000191000000000012326100000045674", "nfseKey.R2"),
        ("3550308229999999900019300000000001232610000004567", "nfseKey.R1"),
        (CNPJ[:8] + "3" + CNPJ[9:], "nfseKey.R5"),
        (CPF[:9] + "1" + CPF[10:], "nfseKey.R5"),
        (CPF[:12] + "A" + CPF[13:], "nfseKey.R5"),
    ],
)
def test_bad_values_raise_invalid_input_naming_the_rule_broken(value: str, rule: str) -> None:
    """Each wrong shape names its rule: R1 length, R2 symbol, R4 misplaced, R5 federal id."""
    calls = [
        (nfse_key.parse, "nfseKey.parse"),
        (nfse_key.get_info, "nfseKey.getInfo"),
    ]
    for call, fn in calls:
        with pytest.raises(BrasilInterfaceError) as caught:
            call(value)
        assert caught.value.kind == ErrorKind.INVALID_INPUT
        assert caught.value.function == fn
        assert caught.value.rule == rule
