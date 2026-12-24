"""Reference client for bcbFocus.getExpectations (domains/bcbFocus/rules.pt-br.md), run against recorded fixtures."""

import datetime as dt
import re
from typing import Any, cast
from urllib.parse import quote

from network import NOT_FOUND, Http, base_url, get
from norm import CAP, RefError, decimal_text, is_digits, trim
from ptax import value_list

WHOLE_MAX = 2**53 - 1  # bcbFocus.R3: a count is a whole number from 0 to 2^53 - 1
PATH = "/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais"
ORDER = "$orderby=Data%20desc,DataReferencia%20desc&$format=json"


def indicator_of(raw: object) -> str:
    """bcbFocus.R1: a string of at most 256 code points, valid text, trimmed, not empty; case is kept."""
    if not isinstance(raw, str):
        raise RefError(kind="invalid_input")
    if len(raw) > CAP:  # C-NORM-8: over the cap is the malformed kind of the parameter (DEC-345)
        raise RefError(kind="invalid_argument")
    try:
        raw.encode("utf-8")
    except UnicodeEncodeError:  # a lone surrogate is not text (C-NORM-1)
        raise RefError(kind="invalid_input") from None
    text = trim(raw)
    if text == "":
        raise RefError(kind="invalid_argument")
    return text


def present(row: dict[str, Any], name: str) -> object:
    """bcbFocus.R3: a key the reply does not send is upstream, null or not."""
    if name not in row:
        raise RefError(kind="upstream")
    return row[name]


def number_or_none(row: dict[str, Any], name: str, *, required: bool) -> str | None:
    """Return a decimal field: a JSON number as text, or None when it may be null (bcbFocus.R3)."""
    v = present(row, name)
    if v is None and not required:
        return None
    return decimal_text(v)


def count_or_none(row: dict[str, Any], name: str, *, required: bool) -> int | None:
    """Return a count: a whole number in value from 0 to 2^53 - 1, or None when it may be null (bcbFocus.R3)."""
    v = present(row, name)
    if v is None and not required:
        return None
    text = decimal_text(v)  # 118.0 is 118; an exponent, a fraction or a non-number is upstream
    if not is_digits(text) or int(text) > WHOLE_MAX:
        raise RefError(kind="upstream")
    return int(text)


def text_or_none(row: dict[str, Any], name: str) -> str | None:
    """Return a text field that may be null (bcbFocus.R3: IndicadorDetalhe)."""
    v = present(row, name)
    if v is None:
        return None
    if not isinstance(v, str):
        raise RefError(kind="upstream")
    return v


def expectation(item: object) -> dict[str, Any]:
    """bcbFocus.R3: one row of the reply becomes an Expectation; any other shape is upstream."""
    if not isinstance(item, dict):
        raise RefError(kind="upstream")
    row = cast("dict[str, Any]", item)
    data, ref, indicador = row.get("Data"), row.get("DataReferencia"), row.get("Indicador")
    if not isinstance(data, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", data):
        raise RefError(kind="upstream")
    try:
        survey = dt.date.fromisoformat(data).isoformat()
    except ValueError:
        raise RefError(kind="upstream") from None
    if not isinstance(ref, str) or not isinstance(indicador, str):
        raise RefError(kind="upstream")
    return {
        "indicator": indicador,
        "detail": text_or_none(row, "IndicadorDetalhe"),
        "surveyDate": survey,
        "referenceYear": ref,
        "mean": number_or_none(row, "Media", required=True),
        "median": number_or_none(row, "Mediana", required=True),
        "standardDeviation": number_or_none(row, "DesvioPadrao", required=True),
        "min": number_or_none(row, "Minimo", required=False),
        "max": number_or_none(row, "Maximo", required=False),
        "respondents": count_or_none(row, "numeroRespondentes", required=False),
        "baseCount": count_or_none(row, "baseCalculo", required=True),
    }


def rows_of(body: object) -> list[dict[str, Any]]:
    """Return the rows of the `value` list of the reply (bcbFocus.R3)."""
    return [expectation(r) for r in value_list(body)]


def answer(contract: dict[str, Any], case: dict[str, Any], http: Http) -> dict[str, object]:
    """Answer one bcbFocus.getExpectations case (options, then indicator: R8)."""
    del contract  # the request is fixed by bcbFocus.R2
    a = case["args"]
    opts: dict[str, Any] = case.get("options") or {}
    base = base_url(opts, "https://olinda.bcb.gov.br")
    name = indicator_of(a[0])
    doubled = name.replace("'", "''")  # OData string literal: a quote is doubled (bcbFocus.R2)
    url = f"{base}{PATH}?$filter=Indicador%20eq%20%27{quote(doubled, safe='')}%27&{ORDER}"
    status, body = get(http, url, also=(NOT_FOUND,))
    if status == NOT_FOUND:
        raise RefError(kind="not_found")
    return {"returns": rows_of(body)}
