# Copyright 2023-2026 Pietro Bondioli
"""Legal nature, the 92 codes of the TNJ 2021 (legalNature.R1 to R14)."""

from typing import cast

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, legal_nature
from brasil_interface.legal_nature import LegalNatureInfo

TABLE_SIZE = 92
CATEGORY_FOUR_SIZE = 6


@pytest.mark.parametrize("value", ["206-2", "2062", "20 62", "-2062-", " 1015 ", "2--062"])
def test_is_valid_accepts_the_printed_codes_with_or_without_the_hyphen_and_with_spaces(
    value: str,
) -> None:
    """The hyphen and the space are separators at any place (C-NORM-3, R8, R9)."""
    assert legal_nature.is_valid(value)


@pytest.mark.parametrize(
    "value",
    [
        "2063",
        "1014",
        "206",
        "20620",
        "206/2",
        "\uff12\uff10\uff16\uff12",  # fullwidth digits
        "\u0662\u0660\u0666\u0662",  # Arabic-Indic digits
        "2062\u00e9",
        "20\n62",
        "",
    ],
)
def test_is_valid_rejects_codes_not_printed_and_wrong_shapes(value: str) -> None:
    """A four digit value that is not printed is not valid, nor is any other shape (R8, R9)."""
    assert not legal_nature.is_valid(value)


def test_is_valid_is_false_for_a_value_that_is_not_text_or_is_over_256_points() -> None:
    """A non-string, or 257 code points before the trim, is false, never a raise (C-NORM-8)."""
    assert not legal_nature.is_valid(cast("str", None))
    assert not legal_nature.is_valid(cast("str", 2062))
    assert legal_nature.is_valid("2062" + " " * 252)
    assert not legal_nature.is_valid("2062" + " " * 253)


def test_get_returns_the_record_of_a_code_or_none() -> None:
    """The record has the canonical code, the name as printed and the first digit (R4, R9, R10)."""
    assert legal_nature.get("206-2") == LegalNatureInfo(
        "2062",
        "Sociedade Empresária Limitada",
        "2",
    )
    assert legal_nature.get("5037") == LegalNatureInfo(
        "5037",
        "Outras Instituições Extraterritoriais",
        "5",
    )
    assert legal_nature.get("2063") is None
    assert legal_nature.get("206") is None
    assert legal_nature.get(cast("str", None)) is None


def test_get_description_returns_the_name_or_none() -> None:
    """The name of a printed code; none for anything else (R4, C-NULL-1)."""
    assert legal_nature.get_description("1015") == "Órgão Público do Poder Executivo Federal"
    assert legal_nature.get_description("2063") is None
    assert legal_nature.get_description("") is None


def test_format_gives_nnn_d_and_names_r8_for_a_wrong_shape() -> None:
    """Format is shape only: 1014 is not printed, yet it formats as 101-4 (R12, C-SIG-2)."""
    assert legal_nature.format("2062") == "206-2"
    assert legal_nature.format(" 2 0 6 2 ") == "206-2"
    assert legal_nature.format("1014") == "101-4"
    with pytest.raises(BrasilInterfaceError) as caught:
        legal_nature.format("206")
    assert caught.value.kind is ErrorKind.INVALID_INPUT
    assert caught.value.rule == "legalNature.R8"
    with pytest.raises(BrasilInterfaceError) as not_text:
        legal_nature.format(cast("str", None))
    assert not_text.value.rule == "legalNature.R8"


def test_parse_gives_the_four_digits() -> None:
    """Parse returns the canonical form (R12)."""
    assert legal_nature.parse("206-2") == "2062"
    with pytest.raises(BrasilInterfaceError) as caught:
        legal_nature.parse("206/2")
    assert caught.value.kind is ErrorKind.INVALID_INPUT


def test_generate_returns_a_code_that_is_valid() -> None:
    """Every generated value is one of the table's codes (R13)."""
    for _ in range(50):
        assert legal_nature.is_valid(legal_nature.generate())


def test_list_returns_the_92_codes_in_ascending_order() -> None:
    """The full table, one record per code, in code order (R5, R14)."""
    everything = legal_nature.list()
    codes = [info.code for info in everything]
    assert len(everything) == TABLE_SIZE
    assert codes == sorted(codes)


def test_list_by_category_returns_one_category_and_rejects_anything_else() -> None:
    """The first digit names the category; other values raise invalid_argument (R10)."""
    assert [info.code for info in legal_nature.list_by_category("5")] == ["5010", "5029", "5037"]
    assert len(legal_nature.list_by_category(" 4 ")) == CATEGORY_FOUR_SIZE
    for bad in ["6", "", "10", "01", "\uff11", cast("str", None), cast("str", 1)]:
        with pytest.raises(BrasilInterfaceError) as caught:
            legal_nature.list_by_category(bad)
        assert caught.value.kind is ErrorKind.INVALID_ARGUMENT
        assert caught.value.rule == "legalNature.R10"
        assert caught.value.field == "category"
