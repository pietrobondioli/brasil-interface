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


# The UF table of the spec (state.R1 to R3, R8 to R11) and its capitals (state.R13).
UF_ROWS = [
    ("11", "RO", "Rondônia", "N", "-04:00", "Porto Velho"),
    ("12", "AC", "Acre", "N", "-05:00", "Rio Branco"),
    ("13", "AM", "Amazonas", "N", None, "Manaus"),
    ("14", "RR", "Roraima", "N", "-04:00", "Boa Vista"),
    ("15", "PA", "Pará", "N", "-03:00", "Belém"),
    ("16", "AP", "Amapá", "N", "-03:00", "Macapá"),
    ("17", "TO", "Tocantins", "N", "-03:00", "Palmas"),
    ("21", "MA", "Maranhão", "NE", "-03:00", "São Luís"),
    ("22", "PI", "Piauí", "NE", "-03:00", "Teresina"),
    ("23", "CE", "Ceará", "NE", "-03:00", "Fortaleza"),
    ("24", "RN", "Rio Grande do Norte", "NE", "-03:00", "Natal"),
    ("25", "PB", "Paraíba", "NE", "-03:00", "João Pessoa"),
    ("26", "PE", "Pernambuco", "NE", "-03:00", "Recife"),
    ("27", "AL", "Alagoas", "NE", "-03:00", "Maceió"),
    ("28", "SE", "Sergipe", "NE", "-03:00", "Aracaju"),
    ("29", "BA", "Bahia", "NE", "-03:00", "Salvador"),
    ("31", "MG", "Minas Gerais", "SE", "-03:00", "Belo Horizonte"),
    ("32", "ES", "Espírito Santo", "SE", "-03:00", "Vitória"),
    ("33", "RJ", "Rio de Janeiro", "SE", "-03:00", "Rio de Janeiro"),
    ("35", "SP", "São Paulo", "SE", "-03:00", "São Paulo"),
    ("41", "PR", "Paraná", "S", "-03:00", "Curitiba"),
    ("42", "SC", "Santa Catarina", "S", "-03:00", "Florianópolis"),
    ("43", "RS", "Rio Grande do Sul", "S", "-03:00", "Porto Alegre"),
    ("50", "MS", "Mato Grosso do Sul", "CO", "-04:00", "Campo Grande"),
    ("51", "MT", "Mato Grosso", "CO", "-04:00", "Cuiabá"),
    ("52", "GO", "Goiás", "CO", "-03:00", "Goiânia"),
    ("53", "DF", "Distrito Federal", "CO", "-03:00", "Brasília"),
]


@pytest.mark.parametrize("row", UF_ROWS)
def test_every_uf_row_is_found_by_code_name_and_its_capital(row: tuple[str, ...]) -> None:
    """Each of the 27 rows is found by code and by name, with its capital (state.R1 to R3, R13)."""
    code, uf, name, region, _zone, capital = row
    assert state.get_by_ibge_code(code) == state.StateInfo(code, uf, name, region)
    assert state.get_name_by_code(code) == name
    assert state.get_code_by_name(name) == code
    assert state.get_capital(uf) == capital


@pytest.mark.parametrize("row", [row for row in UF_ROWS if row[4] is not None])
def test_every_uf_but_amazonas_has_its_utc_offset(row: tuple[str, ...]) -> None:
    """Each UF has one zone, -03:00, -04:00 or -05:00 (state.R8 to R10, R12)."""
    _code, uf, _name, _region, zone, _capital = row
    assert state.get_timezone(uf) == zone


@pytest.mark.parametrize(
    ("region", "ufs"),
    [
        ("N", ["RO", "AC", "AM", "RR", "PA", "AP", "TO"]),
        ("NE", ["MA", "PI", "CE", "RN", "PB", "PE", "AL", "SE", "BA"]),
        ("SE", ["MG", "ES", "RJ", "SP"]),
        ("S", ["PR", "SC", "RS"]),
        ("CO", ["MS", "MT", "GO", "DF"]),
    ],
)
def test_list_by_region_gives_every_uf_of_the_region_in_code_order(
    region: str,
    ufs: list[str],
) -> None:
    """Each region's UFs, in code order (state.R3)."""
    assert [s.uf for s in state.list_by_region(region)] == ufs


def test_get_regions_gives_the_five_regions_with_their_names() -> None:
    """The five regions and their names; the spec sets no order (state.R3)."""
    assert set(state.get_regions()) == {
        state.RegionInfo("N", "Norte"),
        state.RegionInfo("NE", "Nordeste"),
        state.RegionInfo("SE", "Sudeste"),
        state.RegionInfo("S", "Sul"),
        state.RegionInfo("CO", "Centro-Oeste"),
    }


@pytest.mark.parametrize(
    ("name", "code"),
    [
        ("rondonia", "11"),
        ("PARA", "15"),
        ("  Goias ", "52"),
        ("sao   paulo", "35"),
        ("Amapa", "16"),
    ],
)
def test_name_search_ignores_accent_case_and_repeated_spaces(name: str, code: str) -> None:
    """Accents, case and runs of spaces do not change the match (state.R7)."""
    assert state.get_code_by_name(name) == code


@pytest.mark.parametrize("uf", [" am ", "am", "Am"])
def test_capital_and_timezone_read_the_uf_trimmed_and_in_any_case(uf: str) -> None:
    """The UF is trimmed and case-folded before the lookup (state.R5, C-NORM-9)."""
    assert state.get_capital(uf) == "Manaus"
    with pytest.raises(BrasilInterfaceError) as caught:
        state.get_timezone(uf)
    assert caught.value.kind == ErrorKind.UNSUPPORTED


@pytest.mark.parametrize("uf", [None, 13])
def test_capital_raises_invalid_argument_for_a_uf_that_is_not_text(uf: object) -> None:
    """A UF that is not text is invalid_argument on the uf field (state.R5)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        state.get_capital(cast("str", uf))
    assert caught.value.kind == ErrorKind.INVALID_ARGUMENT
    assert caught.value.field == "uf"
