# Copyright 2023-2026 Pietro Bondioli
"""BrasilAPI reply shapes the replay cases do not send: each bad one is upstream (C-ERR-2)."""

from collections.abc import Callable
from typing import Final

import pytest

from brasil_interface_apis import brasil_api
from brasil_interface_apis.errors import ApiErrorKind, BrasilInterfaceApiError
from tests.support import Answer, Recorder

Serve = Callable[[list[Answer]], tuple[str, Recorder]]
Call = Callable[[str], object]

RATE_VALUES: Final = [
    ('[{"nome": "Selic", "valor": 13}]', "13"),
    ('[{"nome": "Selic", "valor": 13.50}]', "13.5"),
    ('[{"nome": "Selic", "valor": 13.0}]', "13"),
    ('[{"nome": "Selic", "valor": 0.0000001}]', "0.0000001"),
]
RATE_OUTSIDE: Final = [
    '[{"nome": "Selic", "valor": 1e-7}]',  # an exponent
    '[{"nome": "Selic", "valor": "13.75"}]',  # text, not a number
    '[{"nome": "Selic", "valor": true}]',
    '[{"nome": "Selic", "valor": null}]',
    '[{"nome": "Selic", "valor": NaN}]',
    '[{"nome": "Selic"}]',  # the value is missing
    '[{"nome": 5, "valor": 13.75}]',  # the name is not text
    '{"nome": "Selic", "valor": 13.75}',  # not a list
]
ISBN: Final = "9788535902778"
SHAPE_CASES: Final[list[tuple[Call, str]]] = [
    (
        lambda url: brasil_api.banks(base_url=url),
        '[{"ispb": "1", "name": "X", "code": "1", "fullName": "X"}]',  # code is not a number
    ),
    (
        lambda url: brasil_api.banks(base_url=url),
        '[{"name": "X", "code": 1, "fullName": "X"}]',  # ispb is missing
    ),
    (lambda url: brasil_api.ddd("11", base_url=url), '{"state": "SP", "cities": [1]}'),
    (lambda url: brasil_api.ddd("11", base_url=url), '{"state": "SP", "cities": "EMBU"}'),
    (
        lambda url: brasil_api.isbn(ISBN, base_url=url),
        (
            '{"isbn": "9788535902778", "title": "T", "subtitle": null, "authors": [1],'
            ' "publisher": null, "year": null}'
        ),
    ),
    (
        lambda url: brasil_api.isbn(ISBN, base_url=url),
        (
            '{"isbn": "9788535902778", "title": "T", "subtitle": null, "authors": ["A"],'
            ' "publisher": null}'
        ),  # year is missing
    ),
    (
        lambda url: brasil_api.cptec(244, base_url=url),
        (
            '{"cidade": "X", "estado": "SP", "atualizado_em": "2026-12-21", "clima": [{"data":'
            ' "2026-12-21", "condicao_desc": "Sol", "min": "18", "max": 30}]}'
        ),  # min is text
    ),
    (
        lambda url: brasil_api.registro_br_availability("exemplo.com.br", base_url=url),
        '{"fqdn": "exemplo.com.br", "status": "PENDING"}',  # a status the library does not know
    ),
    (
        lambda url: brasil_api.isbn(ISBN, base_url=url),
        (
            '{"isbn": "8535902775", "title": "T", "subtitle": null, "authors": ["A"],'
            ' "publisher": null, "year": null}'
        ),  # the isbn has 10 digits, not 13
    ),
    (
        lambda url: brasil_api.ncm("84713012", base_url=url),
        (
            '{"codigo": "8471301", "descricao": "D", "data_inicio": "2000-01-01",'
            ' "data_fim": "9999-12-31"}'
        ),  # the code has 7 digits, not 8
    ),
    (
        lambda url: brasil_api.cnpj("00000000000191", base_url=url),
        (
            '{"cnpj": "00000000000191", "razao_social": "X", "nome_fantasia": "",'
            ' "descricao_situacao_cadastral": "ATIVA", "data_inicio_atividade": null,'
            ' "municipio": "B", "uf": "DF", "cep": "1234567"}'
        ),  # the zip code has 7 digits, not 8
    ),
]


NOT_UTF8: list[tuple[Call, str]] = [
    (lambda url: brasil_api.cnpj("0000000000\ud80011", base_url=url), "cnpj"),
    (lambda url: brasil_api.ddd("1\ud800", base_url=url), "ddd"),
    (lambda url: brasil_api.registro_br_availability("exemplo\ud800.br", base_url=url), "domain"),
]


@pytest.mark.parametrize(("call", "field"), NOT_UTF8)
def test_a_key_that_is_not_valid_utf8_is_invalid_input_before_any_request(
    serve: Serve,
    call: Call,
    field: str,
) -> None:
    """The lone surrogate is refused on entry, so the server sees no request (C-NORM-1)."""
    url, recorder = serve([Answer(body="[]")])
    with pytest.raises(BrasilInterfaceApiError) as caught:
        call(url)
    assert caught.value.kind == ApiErrorKind.INVALID_INPUT
    assert caught.value.rule == "C-NORM-1"
    assert caught.value.field == field
    assert recorder.requests == []


@pytest.mark.parametrize(("body", "value"), RATE_VALUES)
def test_a_rate_value_is_its_short_decimal_text(serve: Serve, body: str, value: str) -> None:
    """A JSON number is written without trailing zeros, and an integer as it is (brasilApi.R18)."""
    url, _ = serve([Answer(body=body)])
    [rate] = brasil_api.rates(base_url=url)
    assert rate.value == value


@pytest.mark.parametrize("body", RATE_OUTSIDE)
def test_a_rate_outside_the_shape_is_upstream(serve: Serve, body: str) -> None:
    """A value with an exponent, a value that is not a number, or a missing field is upstream."""
    url, _ = serve([Answer(body=body)])
    with pytest.raises(BrasilInterfaceApiError) as caught:
        brasil_api.rates(base_url=url)
    assert caught.value.kind == ApiErrorKind.UPSTREAM


@pytest.mark.parametrize(("call", "body"), SHAPE_CASES)
def test_a_reply_outside_the_shape_is_upstream(serve: Serve, call: Call, body: str) -> None:
    """A field of the wrong type, a missing field or a list of the wrong items is upstream."""
    url, _ = serve([Answer(body=body)])
    with pytest.raises(BrasilInterfaceApiError) as caught:
        call(url)
    assert caught.value.kind == ApiErrorKind.UPSTREAM
