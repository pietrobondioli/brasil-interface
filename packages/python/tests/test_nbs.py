# Copyright 2023-2026 Pietro Bondioli
"""NBS, the national services nomenclature code (nbs.R1 to nbs.R4)."""

from typing import cast

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, nbs
from brasil_interface.nbs import NbsInfo


@pytest.mark.parametrize("value", ["1.0101.11.00", "101011100", " 1 0101.11.00\n", "1.0101..11.00"])
def test_is_valid_accepts_the_codes_of_the_table_with_or_without_separators(value: str) -> None:
    """The dots and the spaces are removed before the check (R2, C-NORM-3)."""
    assert nbs.is_valid(value)


@pytest.mark.parametrize(
    "value",
    [
        "1.0101.2",
        "1.0101.99.00",
        "1.0402.11.10",
        "1.0402.11.11",
        "2.0101.11.00",
        "1.0101.11",
        "1-0101-11-00",
        "\uff11.0101.11.00",
        "",
    ],
)
def test_is_valid_rejects_a_heading_row_an_outside_code_or_a_wrong_shape(value: str) -> None:
    """A heading row, a code not in the table, a disputed code and a wrong shape are not codes."""
    assert not nbs.is_valid(value)


def test_is_valid_is_false_for_a_value_that_is_not_text_or_is_over_the_cap() -> None:
    """A non-string or a value over 256 code points is false, never a raise (C-NORM-8)."""
    assert not nbs.is_valid(cast("str", None))
    assert not nbs.is_valid("1" * 257)


def test_get_returns_the_code_and_the_title_of_a_code() -> None:
    """The record: the nine-digit code and the title printed on its row (R3)."""
    assert nbs.get("1.0101.11.00") == NbsInfo(
        code="101011100",
        title="Serviços de construção de edificações residenciais de um e dois pavimentos",
    )
    info = nbs.get("1.2003.24.00")
    assert info is not None
    assert info.title == (
        "Serviços de instalação de maquinários, equipamentos, instrumentos e aparelhos "
        "médico-hospitalares, óticos e de precisão"
    )


@pytest.mark.parametrize(
    "value",
    ["1.0101.2", "1.0402.11.90", "2.0101.11.00", "", "   ", cast("str", None)],
)
def test_get_gives_none_for_a_heading_row_a_disputed_code_or_a_wrong_shape(value: str) -> None:
    """Get never raises for its key: none for anything outside the 915 codes (C-NULL-1)."""
    assert nbs.get(value) is None


def test_format_masks_the_code_as_n_nnnn_nn_nn() -> None:
    """Format gives the N.NNNN.NN.NN mask (R4), after trimming and removing separators."""
    assert nbs.format("101011100") == "1.0101.11.00"
    assert nbs.format(" 1.0101.11.00 ") == "1.0101.11.00"
    assert nbs.format("1.0402.11.10") == "1.0402.11.10"


@pytest.mark.parametrize(
    "value",
    ["1.0101.11", "2.0101.11.00", "", "1" * 300, cast("str", None)],
)
def test_bad_values_raise_invalid_input_naming_nbs_r1(value: str) -> None:
    """Each wrong shape raises invalid_input naming nbs.R1, for format and parse alike."""
    for call, fn in ((nbs.format, "nbs.format"), (nbs.parse, "nbs.parse")):
        with pytest.raises(BrasilInterfaceError) as caught:
            call(value)
        assert caught.value.kind == ErrorKind.INVALID_INPUT
        assert caught.value.function == fn
        assert caught.value.rule == "nbs.R1"


def test_parse_returns_the_nine_digit_form_without_checking_the_table() -> None:
    """Parse gives the 9 digits (R4), even for a code that is not in the table."""
    assert nbs.parse("1.0101.11.00") == "101011100"
    assert nbs.parse("1.0402.11.10") == "104021110"
