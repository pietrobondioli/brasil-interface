# Copyright 2023-2026 Pietro Bondioli
"""CNAE, the economic activity class (R1 to R6)."""

from typing import cast

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, cnae
from brasil_interface.cnae import CnaeInfo

CAP_OK = "4929902" + " " * 249  # 256 code points before trim
CAP_NO = "4929902" + " " * 250  # 257 code points before trim
TRANSPORT = CnaeInfo(
    "4929902",
    "TRANSPORTE RODOVIÁRIO COLETIVO DE PASSAGEIROS, SOB REGIME DE FRETAMENTO, INTERMUNICIPAL, "
    "INTERESTADUAL E INTERNACIONAL",
)


@pytest.mark.parametrize(
    "value",
    [
        "4929902",
        "4929-9/02",
        " 4929902 ",
        "49 29902",
        "4929 -9/ 02",
        "4929902\n",
        "9700500",
        CAP_OK,
    ],
)
def test_is_valid_accepts_the_codes_of_the_list_in_their_forms(value: str) -> None:
    """Seven digits, the printed form, spaces at any place and the ends (R2, R3, C-NORM-8)."""
    assert cnae.is_valid(value)


@pytest.mark.parametrize(
    "value",
    [
        "0111300",
        "0000000",
        "",
        "   ",
        "492990",
        "49299022",
        "49.29902",
        "49.29-9-02",
        "4929-9-02",
        "4929-9/0",
        "4929x02",
        "4929É02",
        "\uff14\uff19\uff12\uff19\uff19\uff10\uff12",
        "\u0664\u0669\u0662\u0669\u0669\u0660\u0662",
        "4929\n902",
        "4929.9x2",
        CAP_NO,
    ],
)
def test_is_valid_is_false_for_codes_outside_the_list_and_wrong_shapes(value: str) -> None:
    """Not in the list, a wrong count, a symbol, a letter, other digits or the cap: false."""
    assert not cnae.is_valid(value)


@pytest.mark.parametrize("value", [cast("str", None), cast("str", 4929902)])
def test_is_valid_is_false_for_a_value_that_is_not_text(value: str) -> None:
    """A value that is not a string is not a code (C-NORM-1): false, never a raise."""
    assert not cnae.is_valid(value)


def test_get_returns_the_record_with_the_description_as_served() -> None:
    """The record: the code and the description, accents kept (R4)."""
    assert cnae.get("4929902") == TRANSPORT
    assert cnae.get("4929-9/02") == TRANSPORT
    assert cnae.get(" 4929902 ") == TRANSPORT
    assert cnae.get(CAP_OK) == TRANSPORT
    assert cnae.get("0111301") == CnaeInfo("0111301", "CULTIVO DE ARROZ")


def test_get_keeps_the_spaces_the_api_serves() -> None:
    """A description with a trailing space is returned as served (R4, DEC-213)."""
    record = cnae.get("5611205")
    assert record is not None
    assert record.description == (
        "BARES E OUTROS ESTABELECIMENTOS ESPECIALIZADOS EM SERVIR BEBIDAS, COM ENTRETENIMENTO "
    )


@pytest.mark.parametrize(
    "value",
    [
        "0111300",
        "0000000",
        "",
        "   ",
        "492990",
        "49.29902",
        "4929x02",
        CAP_NO,
        cast("str", None),
        cast("str", 4929902),
    ],
)
def test_get_gives_none_for_a_code_not_in_the_list_or_a_malformed_key(value: str) -> None:
    """Get never raises for its key: none for anything that is not one of the 1,332 codes."""
    assert cnae.get(value) is None


def test_format_masks_the_code_as_nnnn_n_nn() -> None:
    """Format gives the printed form (R5), after trimming and removing spaces (R3)."""
    assert cnae.format("4929902") == "4929-9/02"
    assert cnae.format("0111301") == "0111-3/01"
    assert cnae.format("4929-9/02") == "4929-9/02"
    assert cnae.format(" 49 29902 ") == "4929-9/02"
    assert cnae.format("0000000") == "0000-0/00"
    assert cnae.format(CAP_OK) == "4929-9/02"


def test_parse_returns_the_seven_digits_without_checking_the_list() -> None:
    """Parse gives the seven digits (R3), also for a code that is not in the list."""
    assert cnae.parse("4929-9/02") == "4929902"
    assert cnae.parse("0111-3/01") == "0111301"
    assert cnae.parse("4929 -9/ 02") == "4929902"
    assert cnae.parse(" 49 29902 ") == "4929902"
    assert cnae.parse("0000000") == "0000000"
    assert cnae.parse(CAP_OK) == "4929902"


@pytest.mark.parametrize(
    ("value", "rule"),
    [
        ("492990", "cnae.R1"),
        ("49299022", "cnae.R1"),
        ("", "cnae.R1"),
        ("   ", "cnae.R1"),
        ("4929x02", "cnae.R1"),
        ("4929A-9/02", "cnae.R1"),
        ("4929É02", "cnae.R1"),
        ("\uff14\uff19\uff12\uff19\uff19\uff10\uff12", "cnae.R1"),
        ("4929\n902", "cnae.R1"),
        (CAP_NO, "cnae.R1"),
        (cast("str", None), "cnae.R1"),
        (cast("str", 4929902), "cnae.R1"),
        ("49.29902", "cnae.R3"),
        ("49.29-9-02", "cnae.R3"),
        ("4929-9-02", "cnae.R3"),
        ("4929-9/0", "cnae.R3"),
        ("4929-902", "cnae.R3"),
        ("4929.9x2", "cnae.R3"),
    ],
)
def test_bad_values_raise_invalid_input_naming_the_rule_broken(value: str, rule: str) -> None:
    """Each wrong value names the first rule of R6 that it breaks (DEC-211)."""
    for call, fn in ((cnae.format, "cnae.format"), (cnae.parse, "cnae.parse")):
        with pytest.raises(BrasilInterfaceError) as caught:
            call(value)
        assert caught.value.kind == ErrorKind.INVALID_INPUT
        assert caught.value.function == fn
        assert caught.value.rule == rule
