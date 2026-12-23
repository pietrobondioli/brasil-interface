"""Reference client for bcbPtax.getRate (domains/bcbPtax/rules.pt-br.md), run against recorded fixtures."""

import datetime as dt
from typing import Any, cast

from bcbsgs import iso
from network import NOT_FOUND, Http, base_url, get
from norm import CAP, RefError, trim

CLOSING = "Fechamento PTAX"  # bcbPtax.R4: the closing bulletin
CODE_LENGTH = 3  # bcbPtax.R1: a currency code is three letters
ALPHA = {chr(c) for c in range(ord("A"), ord("Z") + 1)}


def currency_of(raw: object) -> str:
    """bcbPtax.R1: a string, trimmed, ASCII letters upper-cased, exactly three of them."""
    if not isinstance(raw, str) or len(raw) > CAP:
        raise RefError(kind="invalid_input")  # C-NORM-8: more than 256 code points
    try:
        raw.encode("utf-8")
    except UnicodeEncodeError:  # a lone surrogate is not text (C-NORM-1)
        raise RefError(kind="invalid_input") from None
    text = trim(raw).translate({c: c - 32 for c in range(ord("a"), ord("z") + 1)})
    if len(text) != CODE_LENGTH or not set(text) <= ALPHA:
        raise RefError(kind="invalid_argument")
    return text


def decimal_of(v: object) -> str:
    """bcbPtax.R4 and bcbFocus.R3: the JSON number's text, no trailing zeros in the fraction, no final point."""
    if isinstance(v, bool) or not isinstance(v, int | float):
        raise RefError(kind="upstream")
    text = str(v) if isinstance(v, int) else repr(v)
    if "e" in text or "E" in text:
        raise RefError(kind="upstream")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def value_list(body: object) -> list[object]:
    """Return the `value` list of a reply, or raise upstream (bcbPtax.R4, bcbFocus.R3)."""
    value = cast("dict[str, object]", body).get("value") if isinstance(body, dict) else None
    if not isinstance(value, list):
        raise RefError(kind="upstream")
    return cast("list[object]", value)


def closing_rate(body: object) -> dict[str, Any] | None:
    """bcbPtax.R4 and R5: the latest closing bulletin of the day, or None when there is none."""
    rows: list[dict[str, Any]] = []
    for item in value_list(body):
        if not isinstance(item, dict):
            raise RefError(kind="upstream")
        r = cast("dict[str, Any]", item)
        if not isinstance(r.get("tipoBoletim"), str) or not isinstance(r.get("dataHoraCotacao"), str):
            raise RefError(kind="upstream")
        rows.append(r)
    closing = [r for r in rows if r["tipoBoletim"] == CLOSING]
    if not closing:
        return None
    return max(closing, key=lambda r: r["dataHoraCotacao"])


def answer(contract: dict[str, Any], case: dict[str, Any], http: Http) -> dict[str, object]:
    """Answer one bcbPtax.getRate case with `returns`, or raise the error kind (options, currency, date: R8)."""
    del contract  # the request is fixed by bcbPtax.R3
    a = case["args"]
    opts: dict[str, Any] = case.get("options") or {}
    base = base_url(opts, "https://olinda.bcb.gov.br")
    code = currency_of(a[0])
    day = iso(a[1])
    url = (
        f"{base}/olinda/servico/PTAX/versao/v1/odata/CotacaoMoedaDia(moeda=@moeda,dataCotacao=@dataCotacao)"
        f"?@moeda='{code}'&@dataCotacao='{day.month:02d}-{day.day:02d}-{day.year:04d}'&$format=json"
    )
    status, body = get(http, url, also=(NOT_FOUND,))
    if status == NOT_FOUND:
        raise RefError(kind="not_found")
    row = closing_rate(body)
    if row is None:
        return {"returns": None}
    return {
        "returns": {
            "date": dt.date.isoformat(day),
            "currency": code,
            "buy": decimal_of(row.get("cotacaoCompra")),
            "sell": decimal_of(row.get("cotacaoVenda")),
        }
    }
