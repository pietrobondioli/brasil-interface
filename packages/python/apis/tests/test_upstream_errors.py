# Copyright 2023-2026 Pietro Bondioli
"""A reply of the wrong shape is upstream, and the error names its function (C-ERR-3)."""

from collections.abc import Callable
from typing import Final

import pytest

from brasil_interface_apis import bcb_sgs, ibge
from brasil_interface_apis.errors import ApiErrorKind, BrasilInterfaceApiError
from tests.support import Request

REGION: Final = '{"id":3,"sigla":"SE","nome":"Sudeste"}'
MUNICIPALITY_UF: Final = '"regiao-imediata":{"regiao-intermediaria":{"UF":{"sigla":"SP"}}}'

CASES = [
    pytest.param(
        ibge.list_states,
        '[{"id":35,"sigla":"SP","nome":"x","regiao":{"sigla":"SE","nome":"y"}}]',
        "ibge.listStates",
        id="state-region-without-id",
    ),
    pytest.param(
        ibge.list_states,
        f'[{{"id":35,"nome":"x","regiao":{REGION}}}]',
        "ibge.listStates",
        id="state-without-sigla",
    ),
    pytest.param(
        ibge.list_states,
        '[{"id":35,"sigla":"SP","nome":"x"}]',
        "ibge.listStates",
        id="state-without-region",
    ),
    pytest.param(
        ibge.list_regions,
        '[{"sigla":"N","nome":"Norte"}]',
        "ibge.listRegions",
        id="region-without-id",
    ),
    pytest.param(
        ibge.list_regions,
        '[{"id":1,"nome":"Norte"}]',
        "ibge.listRegions",
        id="region-without-sigla",
    ),
    pytest.param(
        lambda: ibge.list_municipalities("SP"),
        '[{"id":1,"nome":"x"}]',
        "ibge.listMunicipalities",
        id="municipality-without-immediate-region",
    ),
    pytest.param(
        lambda: ibge.list_municipalities("SP"),
        '[{"id":1,"nome":"x","regiao-imediata":{}}]',
        "ibge.listMunicipalities",
        id="municipality-without-intermediate-region",
    ),
    pytest.param(
        lambda: ibge.list_municipalities("SP"),
        '[{"id":1,"nome":"x","regiao-imediata":{"regiao-intermediaria":{}}}]',
        "ibge.listMunicipalities",
        id="municipality-without-uf",
    ),
    pytest.param(
        lambda: ibge.list_municipalities("SP"),
        '[{"id":1,"nome":"x","regiao-imediata":{"regiao-intermediaria":{"UF":{}}}}]',
        "ibge.listMunicipalities",
        id="uf-without-sigla",
    ),
    pytest.param(
        lambda: ibge.list_municipalities("SP"),
        f'[{{"nome":"x",{MUNICIPALITY_UF}}}]',
        "ibge.listMunicipalities",
        id="municipality-without-id",
    ),
    pytest.param(
        lambda: ibge.list_municipalities("SP"),
        f'[{{"id":1,{MUNICIPALITY_UF}}}]',
        "ibge.listMunicipalities",
        id="municipality-without-name",
    ),
    pytest.param(
        lambda: ibge.get_municipality("3550308"),
        f'{{"nome":"x",{MUNICIPALITY_UF}}}',
        "ibge.getMunicipality",
        id="lookup-municipality-without-id",
    ),
    pytest.param(
        lambda: ibge.get_cnae("4929902"),
        '{"descricao":"x","classe":{"id":4922},"observacoes":[]}',
        "ibge.getCnae",
        id="cnae-without-id",
    ),
    pytest.param(
        lambda: ibge.get_cnae("4929902"),
        '{"id":4929902,"descricao":"x","classe":{},"observacoes":[]}',
        "ibge.getCnae",
        id="cnae-class-without-id",
    ),
    pytest.param(
        lambda: ibge.get_cnae("4929902"),
        '{"id":4929902,"descricao":"x","classe":{"id":4922},"observacoes":"x"}',
        "ibge.getCnae",
        id="cnae-observations-not-a-list",
    ),
    pytest.param(
        lambda: bcb_sgs.get_series(433, "2024-01-01", "2024-01-01"),
        "{}",
        "bcbSgs.getSeries",
        id="series-not-a-list",
    ),
    pytest.param(
        lambda: bcb_sgs.get_series(433, "2024-01-01", "2024-01-01"),
        '[{"data":"01/01/2024"}]',
        "bcbSgs.getSeries",
        id="series-point-without-value",
    ),
]


@pytest.mark.parametrize(("call", "body", "function"), CASES)
def test_a_reply_of_the_wrong_shape_is_upstream_and_names_its_function(
    call: Callable[[], object],
    body: str,
    function: str,
    offline: Callable[[str], list[Request]],
) -> None:
    """The error kind is upstream, its function is the spec id of the call, and its rule C-ERR-2."""
    offline(body)
    with pytest.raises(BrasilInterfaceApiError) as caught:
        call()
    error = caught.value
    assert (error.kind, error.function, error.rule) == (ApiErrorKind.UPSTREAM, function, "C-ERR-2")
