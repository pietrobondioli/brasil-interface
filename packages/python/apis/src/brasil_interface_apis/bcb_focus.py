# Copyright 2023-2026 Pietro Bondioli
"""Banco Central Focus: the annual market expectations of one indicator (bcbFocus.R1 to R8)."""

import re
import urllib.parse
from dataclasses import dataclass
from typing import Final

from brasil_interface_apis._isodate import parse_day
from brasil_interface_apis._text import check_utf8, trim, within_cap
from brasil_interface_apis.errors import (
    ApiErrorKind,
    BrasilInterfaceApiError,
    bad_argument,
    bad_input,
)
from brasil_interface_apis.http import (
    NOT_FOUND_STATUS,
    JsonNumber,
    client_of,
    field_of,
    get,
    int_or_null,
    items_of,
    json_of,
    mismatch,
    object_of,
    text_field,
    text_or_null,
)

__all__ = [
    "Expectation",
    "get_expectations",
]

_BASE_URL: Final = "https://olinda.bcb.gov.br"
_PATH: Final = "/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais"
_ORDER: Final = "$orderby=Data%20desc,DataReferencia%20desc&$format=json"
_DECIMAL: Final = re.compile(r"-?[0-9]+(?:\.[0-9]+)?")


@dataclass(frozen=True, slots=True)
class Expectation:
    """One annual expectation of a survey. Decimals are texts, as the BCB writes them."""

    indicator: str
    detail: str | None
    survey_date: str
    reference_year: str
    mean: str
    median: str
    standard_deviation: str
    min: str | None
    max: str | None
    respondents: int | None
    base_count: int


def _indicator_of(fn: str, value: object) -> str:
    """Return the indicator after C-NORM-2, or raise (bcbFocus.R1)."""
    if not isinstance(value, str):
        raise bad_input(fn, "indicator", "bcbFocus.R1", "indicator must be a string")
    if not within_cap(value):
        raise bad_input(fn, "indicator", "bcbFocus.R1", "indicator is longer than 256 code points")
    check_utf8(fn, "indicator", value)
    text = trim(value)
    if not text:
        raise bad_argument(fn, "indicator", "bcbFocus.R1", "indicator is empty")
    return text


def _decimal_of(fn: str, raw: dict[str, object], name: str) -> str:
    """Return a JSON number as short decimal text, no exponent (bcbFocus.R3, brasilApi.R18)."""
    value = field_of(fn, raw, name)
    if type(value) is int:
        return str(value)
    if not isinstance(value, JsonNumber) or _DECIMAL.fullmatch(value.text) is None:
        raise mismatch(fn)
    text = value.text
    return text.rstrip("0").rstrip(".") if "." in text else text


def _optional_decimal_of(fn: str, raw: dict[str, object], name: str) -> str | None:
    """Return a decimal field, or None when the reply sends null (bcbFocus.R3)."""
    return None if field_of(fn, raw, name) is None else _decimal_of(fn, raw, name)


def _expectation_of(fn: str, item: object) -> Expectation:
    """Return one row of the reply (bcbFocus.R3), or raise upstream."""
    raw = object_of(fn, item)
    survey_date = text_field(fn, raw, "Data")
    if parse_day(survey_date) is None:
        raise mismatch(fn)
    base_count = field_of(fn, raw, "baseCalculo")
    if type(base_count) is not int:
        raise mismatch(fn)
    return Expectation(
        indicator=text_field(fn, raw, "Indicador"),
        detail=text_or_null(fn, raw, "IndicadorDetalhe"),
        survey_date=survey_date,
        reference_year=text_field(fn, raw, "DataReferencia"),
        mean=_decimal_of(fn, raw, "Media"),
        median=_decimal_of(fn, raw, "Mediana"),
        standard_deviation=_decimal_of(fn, raw, "DesvioPadrao"),
        min=_optional_decimal_of(fn, raw, "Minimo"),
        max=_optional_decimal_of(fn, raw, "Maximo"),
        respondents=int_or_null(fn, raw, "numeroRespondentes"),
        base_count=base_count,
    )


def get_expectations(
    indicator: str,
    /,
    *,
    base_url: str | None = None,
    timeout: float = 10,
    user_agent: str | None = None,
) -> list[Expectation]:
    """Return every annual row of one Focus indicator, newest survey first. One request."""
    fn = "bcbFocus.getExpectations"
    client = client_of(fn, _BASE_URL, base_url, timeout, user_agent)
    text = _indicator_of(fn, indicator)
    quoted = urllib.parse.quote(text.replace("'", "''"), safe="")
    path = f"{_PATH}?$filter=Indicador%20eq%20%27{quoted}%27&{_ORDER}"
    reply = get(client, path)
    if reply.status == NOT_FOUND_STATUS:
        msg = f"{fn}: HTTP 404"
        raise BrasilInterfaceApiError(ApiErrorKind.NOT_FOUND, fn, msg, rule="bcbFocus.R6")
    rows = items_of(fn, field_of(fn, object_of(fn, json_of(reply.text)), "value"))
    return [_expectation_of(fn, row) for row in rows]
