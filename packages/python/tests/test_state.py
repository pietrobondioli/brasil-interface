# Copyright 2023-2026 Pietro Bondioli
"""Federative units (state.R1 to R12)."""

from typing import cast

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, state

UFS = 27


def test_finds_a_uf_by_its_two_digit_ibge_code_after_trimming() -> None:
    """A 2-digit code finds the row, with the region as its code (state.R1 to R3)."""
    assert state.get_by_ibge_code(" 35 ") == state.StateInfo("35", "SP", "São Paulo", "SE")
    assert state.get_name_by_code("11") == "Rondônia"


@pytest.mark.parametrize(
    "key",
    ["", "3", "99", "003", "SP", "\uff13\uff15", "3" * 257, "35" + " " * 300, 35],
)
def test_code_lookups_give_none_for_an_absent_malformed_or_non_text_key(key: object) -> None:
    """A key with no row, malformed or not text, gives None and never raises (C-NULL-1)."""
    assert state.get_by_ibge_code(cast("str", key)) is None
    assert state.get_name_by_code(cast("str", key)) is None


@pytest.mark.parametrize(
    ("name", "code"),
    [
        ("Pará", "15"),
        ("sao  paulo", "35"),
        ("  São   Paulo ", "35"),
        ("PARANÁ", "41"),
    ],
)
def test_finds_a_uf_by_name_ignoring_accents_case_and_spaces(name: str, code: str) -> None:
    """Accents, case and runs of spaces do not matter in a name (state.R7, C-NORM-10)."""
    assert state.get_code_by_name(name) == code


@pytest.mark.parametrize("name", ["Par", "", "Fernando de Noronha", cast("str", None)])
def test_name_lookup_gives_none_for_a_partial_empty_or_non_text_name(name: str) -> None:
    """There is no partial search, and an empty or non-text name finds nothing (state.R7)."""
    assert state.get_code_by_name(name) is None


@pytest.mark.parametrize(
    ("uf", "offset"),
    [
        ("AC", "-05:00"),
        ("DF", "-03:00"),
        ("MS", "-04:00"),
        ("sp", "-03:00"),
        ("SP" + " " * 300, "-03:00"),
    ],
)
def test_get_timezone_gives_the_utc_offset_text(uf: str, offset: str) -> None:
    """The offset is `-HH:MM`, and the UF is read in any case (state.R8 to R12)."""
    assert state.get_timezone(uf) == offset


def test_get_timezone_raises_unsupported_for_am_and_argument_error_for_unknown_uf() -> None:
    """AM has no offset table: unsupported (state.R11). An unknown UF is an argument error."""
    with pytest.raises(BrasilInterfaceError) as am:
        state.get_timezone("AM")
    assert am.value.kind == ErrorKind.UNSUPPORTED
    with pytest.raises(BrasilInterfaceError) as unknown:
        state.get_timezone("XX")
    assert unknown.value.kind == ErrorKind.INVALID_ARGUMENT
    assert unknown.value.field == "uf"


@pytest.mark.parametrize(
    ("uf", "capital"),
    [("SP", "São Paulo"), ("DF", "Brasília"), ("AC", "Rio Branco"), ("AM", "Manaus")],
)
def test_get_capital_gives_the_capital_municipality_even_for_am(uf: str, capital: str) -> None:
    """The capital of the UF, AM included, which has no timezone table (state.R13)."""
    assert state.get_capital(uf) == capital


def test_get_capital_raises_invalid_argument_for_unknown_uf() -> None:
    """An unknown UF is an argument error, not unsupported (state.R5)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        state.get_capital("XX")
    assert caught.value.kind == ErrorKind.INVALID_ARGUMENT
    assert caught.value.field == "uf"


def test_list_gives_the_27_ufs_in_ibge_code_order() -> None:
    """All 27 rows, in ascending IBGE code order (state.R1)."""
    everyone = state.list()
    assert len(everyone) == UFS
    assert everyone[0] == state.StateInfo("11", "RO", "Rondônia", "N")
    assert [s.ibge_code for s in everyone] == sorted(s.ibge_code for s in everyone)


@pytest.mark.parametrize(
    ("region", "ufs"),
    [
        ("SE", ["MG", "ES", "RJ", "SP"]),
        (" co ", ["MS", "MT", "GO", "DF"]),
        ("n", ["RO", "AC", "AM", "RR", "PA", "AP", "TO"]),
        ("N" + " " * 300, ["RO", "AC", "AM", "RR", "PA", "AP", "TO"]),
    ],
)
def test_list_by_region_takes_the_region_code_after_trimming_and_case(
    region: str,
    ufs: list[str],
) -> None:
    """The region code is trimmed and ASCII case folds (C-NORM-5)."""
    assert [s.uf for s in state.list_by_region(region)] == ufs


@pytest.mark.parametrize("region", ["XX", "", "NO", "\u017fe", cast("str", None)])
def test_list_by_region_raises_invalid_argument_for_any_other_region(region: str) -> None:
    """Only N, NE, SE, S and CO are regions; a long s (U+017F) does not fold to S (state.R6)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        state.list_by_region(region)
    assert caught.value.kind == ErrorKind.INVALID_ARGUMENT
    assert caught.value.field == "region"


def test_non_text_uf_or_region_raises_invalid_argument_naming_its_field_and_rule() -> None:
    """A uf or region that is not text is an argument error on that field (state.R5, state.R6)."""
    with pytest.raises(BrasilInterfaceError) as uf_none:
        state.get_timezone(cast("str", None))
    assert uf_none.value.kind == ErrorKind.INVALID_ARGUMENT
    assert uf_none.value.field == "uf"
    assert uf_none.value.rule == "state.R5"
    with pytest.raises(BrasilInterfaceError) as uf_int:
        state.get_timezone(cast("str", 5))
    assert uf_int.value.kind == ErrorKind.INVALID_ARGUMENT
    assert uf_int.value.field == "uf"
    assert uf_int.value.rule == "state.R5"
    with pytest.raises(BrasilInterfaceError) as region_none:
        state.list_by_region(cast("str", None))
    assert region_none.value.kind == ErrorKind.INVALID_ARGUMENT
    assert region_none.value.field == "region"
    assert region_none.value.rule == "state.R6"


def test_get_regions_gives_the_five_regions_in_code_order() -> None:
    """Five regions with their names, in code order (state.R3)."""
    assert state.get_regions() == [
        state.RegionInfo("CO", "Centro-Oeste"),
        state.RegionInfo("N", "Norte"),
        state.RegionInfo("NE", "Nordeste"),
        state.RegionInfo("S", "Sul"),
        state.RegionInfo("SE", "Sudeste"),
    ]
