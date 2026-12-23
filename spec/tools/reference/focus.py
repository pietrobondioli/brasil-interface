"""Reference client for bcbFocus.getExpectations (domains/bcbFocus/rules.pt-br.md), run against recorded fixtures."""

import datetime as dt
import re
from typing import Any
from urllib.parse import quote

from bcbsgs import iso
from network import base_url, get
from norm import CAP, JSON, RefError, trim
from ptax import decimal_of

PATH = "/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais"
ORDER = "$orderby=Data%20desc,DataReferencia%20desc&$format=json"


def indicator_of(raw: object) -> str:
    """bcbFocus.R1: a string of at most 256 code points, valid text, trimmed, not empty; case is kept."""
    if not isinstance(raw, str) or len(raw) > CAP:
        raise RefError(kind="invalid_input")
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
    """A decimal field: a JSON number as text, or null when the field may be null (bcbFocus.R3)."""
    v = present(row, name)
    if v is None and not required:
        return None
    return decimal_of(v)


def int_or_none(row: dict[str, Any], name: str, *, required: bool) -> int | None:
    """An integer field: a JSON integer, or null when the field may be null (bcbFocus.R3)."""
    v = present(row, name)
    if v is None and not required:
        return None
    if isinstance(v, bool) or not isinstance(v, int):
        raise RefError(kind="upstream")
    return v


def text_or_none(row: dict[str, Any], name: str) -> str | None:
    """A text field that may be null (bcbFocus.R3: IndicadorDetalhe)."""
    v = present(row, name)
    if v is None:
        return None
    if not isinstance(v, str):
        raise RefError(kind="upstream")
    return v


def expectation(row: object) -> dict[str, Any]:
    """bcbFocus.R3: one row of the reply becomes an Expectation; any other shape is upstream."""
    if not isinstance(row, dict):
        raise RefError(kind="upstream")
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
        "respondents": int_or_none(row, "numeroRespondentes", required=False),
        "baseCount": int_or_none(row, "baseCalculo", required=True),
    }


def rows_of(body: JSON) -> list[dict[str, Any]]:
    """The `value` list of the reply (bcbFocus.R3)."""
    if not isinstance(body, dict) or not isinstance(body.get("value"), list):
        raise RefError(kind="upstream")
    return [expectation(r) for r in body["value"]]


def answer(contract: dict[str, Any], case: dict[str, Any], http: Any) -> dict[str, object]:
    """Answer one bcbFocus.getExpectations case (options, then indicator: R8)."""
    del contract  # the request is fixed by bcbFocus.R2
    a = case["args"]
    opts: dict[str, Any] = case.get("options") or {}
    base = base_url(opts, "https://olinda.bcb.gov.br")
    name = indicator_of(a[0])
    doubled = name.replace("'", "''")  # OData string literal: a quote is doubled (bcbFocus.R2)
    url = f"{base}{PATH}?$filter=Indicador%20eq%20%27{quote(doubled, safe='')}%27&{ORDER}"
    status, body = get(http, url, also=(404,))
    if status == 404:
        raise RefError(kind="not_found")
    return {"returns": rows_of(body)}
