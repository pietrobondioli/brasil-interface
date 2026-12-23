"""Reference client for bcbPtax.getRate (domains/bcbPtax/rules.pt-br.md), run against recorded fixtures."""

import datetime as dt
import re
from typing import Any

from bcbsgs import iso
from network import base_url, get
from norm import CAP, JSON, RefError, trim

CLOSING = "Fechamento PTAX"  # bcbPtax.R4: the closing bulletin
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
    if len(text) != 3 or not set(text) <= ALPHA:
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


def closing_rate(body: JSON) -> dict[str, Any] | None:
    """bcbPtax.R4 and R5: the latest closing bulletin of the day, or None when there is none."""
    if not isinstance(body, dict) or not isinstance(body.get("value"), list):
        raise RefError(kind="upstream")
    rows: list[dict[str, Any]] = []
    for r in body["value"]:
        if not isinstance(r, dict) or not isinstance(r.get("tipoBoletim"), str):
            raise RefError(kind="upstream")
        if not isinstance(r.get("dataHoraCotacao"), str):
            raise RefError(kind="upstream")
        rows.append(r)
    closing = [r for r in rows if r["tipoBoletim"] == CLOSING]
    if not closing:
        return None
    best = max(closing, key=lambda r: r["dataHoraCotacao"])
    return best


def answer(contract: dict[str, Any], case: dict[str, Any], http: Any) -> dict[str, object]:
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
    status, body = get(http, url, also=(404,))
    if status == 404:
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
