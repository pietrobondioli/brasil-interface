# Copyright 2023-2026 Pietro Bondioli
"""What every public call sends, and what its errors name: options, fields and rules."""

import contextlib
import json
from collections.abc import Callable, Iterator
from functools import partial
from typing import Any

import pytest

from brasil_interface_apis import bcb_focus, bcb_ptax, bcb_sgs, brasil_api, cep
from brasil_interface_apis.errors import ApiErrorKind, BrasilInterfaceApiError
from brasil_interface_apis.http import DEFAULT_TIMEOUT
from tests.support import Answer, Recorder, Request

Offline = Callable[[str], list[Request]]
Serve = Callable[[list[Answer]], tuple[str, Recorder]]
Call = Callable[..., object]
type Json = dict[str, Json] | list[Json] | str | int | float | bool | None

# Every public call with the arguments it needs, and the spec id its errors and client carry.
CALLS: list[tuple[str, Call]] = [
    ("bcbFocus.getExpectations", partial(bcb_focus.get_expectations, "IPCA")),
    ("bcbPtax.getRate", partial(bcb_ptax.get_rate, "USD", "2024-03-15")),
    ("bcbSgs.getSeries", partial(bcb_sgs.get_series, 12, "2024-03-01", "2024-03-02")),
    ("bcbSgs.selic", partial(bcb_sgs.selic, "2024-03-01", "2024-03-02")),
    ("bcbSgs.ipca", partial(bcb_sgs.ipca, "2024-03-01", "2024-03-02")),
    ("bcbSgs.cdi", partial(bcb_sgs.cdi, "2024-03-01", "2024-03-02")),
    ("cep.getAddressInfo", partial(cep.get_address_info, "01001000")),
    ("cep.getInfoByAddress", partial(cep.get_info_by_address, "SP", "Sao Paulo", "Praca")),
    ("brasilApi.cnpj", partial(brasil_api.cnpj, "11222333000181")),
    ("brasilApi.banks", brasil_api.banks),
    ("brasilApi.ddd", partial(brasil_api.ddd, "11")),
    ("brasilApi.holidays", partial(brasil_api.holidays, 2024)),
    ("brasilApi.fipe", brasil_api.fipe),
    ("brasilApi.isbn", partial(brasil_api.isbn, "9788535902778")),
    ("brasilApi.ncm", partial(brasil_api.ncm, "84713012")),
    ("brasilApi.pixParticipants", brasil_api.pix_participants),
    (
        "brasilApi.registroBrAvailability",
        partial(brasil_api.registro_br_availability, "exemplo.com.br"),
    ),
    ("brasilApi.rates", brasil_api.rates),
    ("brasilApi.cptec", partial(brasil_api.cptec, 244)),
]


@pytest.mark.parametrize(("spec", "call"), CALLS)
def test_a_call_without_options_uses_the_default_timeout_and_an_absolute_url(
    offline: Offline,
    spec: str,
    call: Call,
) -> None:
    """The default timeout is 10 seconds, and the default address is the provider's (C-NET-2)."""
    requests = offline("{}")
    with contextlib.suppress(BrasilInterfaceApiError):
        call()
    client = requests[0][0]
    assert client.fn == spec
    assert client.timeout == DEFAULT_TIMEOUT
    assert client.base_url.startswith("https://")


@pytest.mark.parametrize(("spec", "call"), CALLS)
def test_a_given_url_timeout_and_user_agent_are_the_ones_sent(
    offline: Offline,
    spec: str,
    call: Call,
) -> None:
    """Each option the caller gives reaches the client as given (C-NET-2)."""
    requests = offline("{}")
    with contextlib.suppress(BrasilInterfaceApiError):
        call(base_url="https://example.test", timeout=3, user_agent="probe/1")
    client = requests[0][0]
    assert (client.fn, client.base_url, client.timeout, client.user_agent) == (
        spec,
        "https://example.test",
        3,
        "probe/1",
    )


CNPJ: dict[str, Any] = {
    "cnpj": "11222333000181",
    "razao_social": "EMPRESA",
    "nome_fantasia": "",
    "descricao_situacao_cadastral": "ATIVA",
    "data_inicio_atividade": "2000-01-01",
    "municipio": "BRASILIA",
    "uf": "DF",
    "cep": "70000000",
}
ISBN: dict[str, Any] = {
    "isbn": "9788535902778",
    "title": "T",
    "subtitle": "S",
    "authors": ["A"],
    "publisher": "P",
    "year": 2020,
}
PIX_PARTICIPANT: dict[str, Any] = {
    "ispb": "1",
    "nome": "N",
    "nome_reduzido": "R",
    "modalidade_participacao": "DIRETA",
    "tipo_participacao": "PSTI",
    "inicio_operacao": "2020-01-01",
}
VIA_CEP: dict[str, Any] = {
    "cep": "01001-000",
    "uf": "SP",
    "localidade": "Sao Paulo",
    "bairro": "Se",
    "logradouro": "Praca da Se",
}
# A reply that each public call parses, with a record for every key it reads (nested ones too).
RECORDS: list[tuple[str, Call, Json]] = [
    ("brasilApi.cnpj", lambda: brasil_api.cnpj("11222333000181"), CNPJ),
    (
        "brasilApi.banks",
        brasil_api.banks,
        [{"ispb": "1", "name": "N", "code": 1, "fullName": "F"}],
    ),
    ("brasilApi.ddd", lambda: brasil_api.ddd("11"), {"state": "SP", "cities": ["EMBU"]}),
    (
        "brasilApi.holidays",
        lambda: brasil_api.holidays(2024),
        [{"date": "2024-01-01", "name": "N", "type": "national"}],
    ),
    ("brasilApi.fipe", brasil_api.fipe, [{"valor": "1", "nome": "Acura"}]),
    ("brasilApi.isbn", lambda: brasil_api.isbn("9788535902778"), ISBN),
    (
        "brasilApi.ncm",
        lambda: brasil_api.ncm("84713012"),
        {
            "codigo": "84713012",
            "descricao": "D",
            "data_inicio": "2000-01-01",
            "data_fim": "9999-12-31",
        },
    ),
    ("brasilApi.pixParticipants", brasil_api.pix_participants, [PIX_PARTICIPANT]),
    (
        "brasilApi.registroBrAvailability",
        lambda: brasil_api.registro_br_availability("exemplo.com.br"),
        {"fqdn": "exemplo.com.br", "status": "AVAILABLE"},
    ),
    ("brasilApi.rates", brasil_api.rates, [{"nome": "Selic", "valor": 13.75}]),
    (
        "brasilApi.cptec",
        lambda: brasil_api.cptec(244),
        {
            "cidade": "X",
            "estado": "SP",
            "atualizado_em": "2026-12-21",
            "clima": [{"data": "2026-12-21", "condicao_desc": "Sol", "min": 18, "max": 30}],
        },
    ),
    ("cep.getAddressInfo", lambda: cep.get_address_info("01001000"), VIA_CEP),
    (
        "cep.getInfoByAddress",
        lambda: cep.get_info_by_address("SP", "Sao Paulo", "Praca"),
        [VIA_CEP],
    ),
]


def _paths(value: Json, prefix: tuple[str | int, ...] = ()) -> Iterator[tuple[str | int, ...]]:
    """Every path into a JSON value, to each object key and list index, depth first."""
    if isinstance(value, dict):
        for key, child in value.items():
            yield (*prefix, key)
            yield from _paths(child, (*prefix, key))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield (*prefix, index)
            yield from _paths(child, (*prefix, index))


def _replaced(body: Json, path: tuple[str | int, ...]) -> str:
    """Return the reply with the value at this path replaced by an object, a wrong type."""
    copy: Any = json.loads(json.dumps(body))
    parent = copy
    for step in path[:-1]:
        parent = parent[step]
    parent[path[-1]] = {}
    return json.dumps(copy)


@pytest.mark.parametrize(("spec", "call", "body"), RECORDS)
def test_a_field_of_the_wrong_type_is_upstream_and_names_its_function(
    offline: Offline,
    spec: str,
    call: Call,
    body: Json,
) -> None:
    """A field of the wrong type is upstream, and the error names the function that read it."""
    for path in _paths(body):
        offline(_replaced(body, path))
        with pytest.raises(BrasilInterfaceApiError) as caught:
            call()
        assert (caught.value.kind, caught.value.function) == (ApiErrorKind.UPSTREAM, spec), path


def test_an_optional_field_that_is_set_is_kept(offline: Offline) -> None:
    """A set subtitle, publisher, year, opening date and start date are read, not dropped."""
    offline(json.dumps(ISBN))
    book = brasil_api.isbn("9788535902778")
    assert (book.subtitle, book.publisher, book.year, book.authors) == ("S", "P", 2020, ("A",))
    offline(json.dumps(CNPJ))
    company = brasil_api.cnpj("11222333000181")
    assert (company.opened_on, company.zip_code) == ("2000-01-01", "70000000")
    offline(json.dumps([PIX_PARTICIPANT]))
    [institution] = brasil_api.pix_participants()
    assert institution.started_on == "2020-01-01"


@pytest.mark.parametrize(
    ("call", "field", "rule", "kind"),
    [
        (lambda: brasil_api.cnpj("1234"), "cnpj", "brasilApi.R3", ApiErrorKind.INVALID_ARGUMENT),
        (lambda: brasil_api.ddd("1"), "ddd", "brasilApi.R6", ApiErrorKind.INVALID_ARGUMENT),
        (lambda: brasil_api.isbn("123"), "isbn", "brasilApi.R11", ApiErrorKind.INVALID_ARGUMENT),
        (lambda: brasil_api.ncm("123"), "code", "brasilApi.R13", ApiErrorKind.INVALID_ARGUMENT),
        (lambda: brasil_api.holidays(1899), "year", "brasilApi.R8", ApiErrorKind.INVALID_ARGUMENT),
        (lambda: brasil_api.holidays(2200), "year", "brasilApi.R8", ApiErrorKind.INVALID_ARGUMENT),
        (lambda: brasil_api.cptec(0), "cityId", "brasilApi.R19", ApiErrorKind.INVALID_ARGUMENT),
        (lambda: brasil_api.cptec(2**53), "cityId", "brasilApi.R19", ApiErrorKind.INVALID_ARGUMENT),
        (
            lambda: brasil_api.registro_br_availability("exemplo"),
            "domain",
            "brasilApi.R16",
            ApiErrorKind.INVALID_ARGUMENT,
        ),
        (
            lambda: brasil_api.registro_br_availability("a" * 251 + ".br"),
            "domain",
            "brasilApi.R16",
            ApiErrorKind.INVALID_ARGUMENT,
        ),
    ],
)
def test_a_value_out_of_its_rule_names_the_field_and_the_rule_before_any_request(
    offline: Offline,
    call: Call,
    field: str,
    rule: str,
    kind: ApiErrorKind,
) -> None:
    """The error of a bad argument names its field and its rule, and no request is sent."""
    requests = offline("{}")
    with pytest.raises(BrasilInterfaceApiError) as caught:
        call()
    assert (caught.value.kind, caught.value.field, caught.value.rule) == (kind, field, rule)
    assert requests == []


REFUSALS: list[tuple[Callable[[str], object], str, str]] = [
    (lambda url: brasil_api.cnpj("11222333000181", base_url=url), "cnpj", "brasilApi.R3"),
    (lambda url: brasil_api.ddd("11", base_url=url), "ddd", "brasilApi.R6"),
    (lambda url: brasil_api.isbn("9788535902778", base_url=url), "isbn", "brasilApi.R11"),
]


@pytest.mark.parametrize(("call", "field", "rule"), REFUSALS)
def test_a_refused_value_is_invalid_input_naming_the_field_and_the_rule(
    serve: Serve,
    call: Callable[[str], object],
    field: str,
    rule: str,
) -> None:
    """A 400 reply to a value the service refuses is invalid_input with that field and rule."""
    url, _ = serve([Answer(status=400, body="{}")])
    with pytest.raises(BrasilInterfaceApiError) as caught:
        call(url)
    assert (caught.value.kind, caught.value.field, caught.value.rule) == (
        ApiErrorKind.INVALID_INPUT,
        field,
        rule,
    )


def test_the_longest_br_domain_is_sent(offline: Offline) -> None:
    """A `.br` name of 253 characters is a valid argument (brasilApi.R16)."""
    domain = "a" * 250 + ".br"
    requests = offline(json.dumps({"fqdn": domain, "status": "AVAILABLE"}))
    assert brasil_api.registro_br_availability(domain).available is True
    assert requests[0][1].endswith(domain)


def test_a_holiday_year_at_each_end_of_its_range_is_sent(offline: Offline) -> None:
    """The years 1900 and 2199 are valid; the request path names the year (brasilApi.R8)."""
    requests = offline("[]")
    brasil_api.holidays(1900)
    brasil_api.holidays(2199)
    assert [path for _, path in requests] == ["/api/feriados/v1/1900", "/api/feriados/v1/2199"]


def test_a_city_code_at_each_end_of_its_range_is_sent(offline: Offline) -> None:
    """The city codes 1 and 2^53 - 1 are valid arguments (brasilApi.R19)."""
    requests = offline("{}")
    with contextlib.suppress(BrasilInterfaceApiError):
        brasil_api.cptec(1)
    with contextlib.suppress(BrasilInterfaceApiError):
        brasil_api.cptec(2**53 - 1)
    assert [path for _, path in requests] == [
        "/api/cptec/v1/clima/previsao/1",
        f"/api/cptec/v1/clima/previsao/{2**53 - 1}",
    ]


def test_the_latest_closing_bulletin_wins_whatever_the_order(offline: Offline) -> None:
    """Of the closing bulletins of a day, the one with the latest time is the rate (bcbPtax.R4)."""
    offline(
        json.dumps(
            {
                "value": [
                    {
                        "tipoBoletim": "Fechamento PTAX",
                        "dataHoraCotacao": "2024-03-15 14:00:00.000",
                        "cotacaoCompra": 5.2,
                        "cotacaoVenda": 5.3,
                    },
                    {
                        "tipoBoletim": "Fechamento PTAX",
                        "dataHoraCotacao": "2024-03-15 13:00:00.000",
                        "cotacaoCompra": 5.1,
                        "cotacaoVenda": 5.2,
                    },
                ],
            },
        ),
    )
    rate = bcb_ptax.get_rate("USD", "2024-03-15")
    assert rate is not None
    assert (rate.buy, rate.sell) == ("5.2", "5.3")
