# Copyright 2023-2026 Pietro Bondioli
"""Banco Central PTAX: the closing rate of a currency on a day (bcbPtax.R1 to R8)."""

import datetime as dt
import re
import string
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
    items_of,
    json_of,
    mismatch,
    object_of,
    text_field,
)

__all__ = [
    "PtaxRate",
    "get_rate",
]

_BASE_URL: Final = "https://olinda.bcb.gov.br"
_CLOSING: Final = "Fechamento PTAX"  # bcbPtax.R4: the closing bulletin
_CURRENCY: Final = re.compile(r"[A-Z]{3}")
_UPPER: Final = str.maketrans(string.ascii_lowercase, string.ascii_uppercase)
_DECIMAL: Final = re.compile(r"-?[0-9]+(?:\.[0-9]+)?")


@dataclass(frozen=True, slots=True)
class PtaxRate:
    """The closing PTAX rate of one currency on one day. `buy` and `sell` are decimal texts."""

    date: str
    currency: str
    buy: str
    sell: str


def _currency_of(fn: str, value: object) -> str:
    """Return the currency code after C-NORM-2 and C-NORM-5, or raise (bcbPtax.R1)."""
    if not isinstance(value, str):
        raise bad_input(fn, "currency", "bcbPtax.R1", "currency must be a string")
    if not within_cap(value):
        raise bad_input(fn, "currency", "bcbPtax.R1", "currency is longer than 256 code points")
    check_utf8(fn, "currency", value)
    code = trim(value).translate(_UPPER)
    if _CURRENCY.fullmatch(code) is None:
        raise bad_argument(fn, "currency", "bcbPtax.R1", "currency must be three letters")
    return code


def _decimal_of(fn: str, raw: dict[str, object], name: str) -> str:
    """Return a JSON number as short decimal text, no exponent (bcbPtax.R4, brasilApi.R18)."""
    value = field_of(fn, raw, name)
    if type(value) is int:
        return str(value)
    if not isinstance(value, JsonNumber) or _DECIMAL.fullmatch(value.text) is None:
        raise mismatch(fn)
    text = value.text
    return text.rstrip("0").rstrip(".") if "." in text else text


def _closing_of(fn: str, body: object) -> dict[str, object] | None:
    """Return the latest closing bulletin of a reply (bcbPtax.R4), or None (R5)."""
    rows = items_of(fn, field_of(fn, object_of(fn, body), "value"))
    best: dict[str, object] | None = None
    best_time = ""
    for row in rows:
        record = object_of(fn, row)
        bulletin = text_field(fn, record, "tipoBoletim")
        time = text_field(fn, record, "dataHoraCotacao")
        if bulletin == _CLOSING and (best is None or time > best_time):
            best = record
            best_time = time
    return best


def get_rate(
    currency: str,
    date: str,
    /,
    *,
    base_url: str | None = None,
    timeout: float = 10,
    user_agent: str | None = None,
) -> PtaxRate | None:
    """Return the closing PTAX rate of `currency` on `date`, or None when there is none."""
    fn = "bcbPtax.getRate"
    client = client_of(fn, _BASE_URL, base_url, timeout, user_agent)
    code = _currency_of(fn, currency)
    day = parse_day(date)
    if day is None:
        raise bad_input(fn, "date", "bcbPtax.R2", "date is not an ISO date")
    asked = dt.date.fromordinal(day)
    path = (
        "/olinda/servico/PTAX/versao/v1/odata/CotacaoMoedaDia(moeda=@moeda,dataCotacao=@dataCotacao)"
        f"?@moeda='{code}'&@dataCotacao='{asked.month:02d}-{asked.day:02d}-{asked.year:04d}'"
        "&$format=json"
    )
    reply = get(client, path)
    if reply.status == NOT_FOUND_STATUS:
        msg = f"{fn}: HTTP 404"
        raise BrasilInterfaceApiError(ApiErrorKind.NOT_FOUND, fn, msg, rule="bcbPtax.R6")
    row = _closing_of(fn, json_of(reply.text))
    if row is None:
        return None
    return PtaxRate(
        date=asked.isoformat(),
        currency=code,
        buy=_decimal_of(fn, row, "cotacaoCompra"),
        sell=_decimal_of(fn, row, "cotacaoVenda"),
    )
