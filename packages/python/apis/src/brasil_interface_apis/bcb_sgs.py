# Copyright 2023-2026 Pietro Bondioli
"""Banco Central time series (SGS): the points of a series between two dates (bcbSgs.R1 to R8)."""

import datetime as dt
import re
from dataclasses import dataclass
from typing import Final, cast

from brasil_interface_apis._isodate import parse_day, ten_years_later
from brasil_interface_apis.errors import ApiErrorKind, BrasilInterfaceApiError, bad_argument
from brasil_interface_apis.http import (
    NOT_FOUND_STATUS,
    Client,
    client_of,
    get,
    items_of,
    json_of,
    mismatch,
    object_of,
)

__all__ = [
    "SeriesPoint",
    "cdi",
    "get_series",
    "ipca",
    "selic",
]

_BASE_URL: Final = "https://api.bcb.gov.br"
_REPLY_DATE: Final = re.compile(r"(?P<day>[0-9]{2})/(?P<month>[0-9]{2})/(?P<year>[0-9]{4})")
_DECIMAL: Final = re.compile(r"-?[0-9]+(?:\.[0-9]+)?")
_MAX_SAFE_INTEGER: Final = 2**53 - 1


@dataclass(frozen=True, slots=True)
class SeriesPoint:
    """One point of a series: its ISO date and its value as the API writes it."""

    date: str
    value: str


def _day_of(fn: str, value: object) -> int:
    """Return the day of a date argument, or raise invalid_input (bcbSgs.R2)."""
    day = parse_day(value)
    if day is None:
        msg = f"{fn}: not an ISO date: {value}"
        raise BrasilInterfaceApiError(ApiErrorKind.INVALID_INPUT, fn, msg, rule="bcbSgs.R2")
    return day


def _windows(start: int, end: int) -> list[tuple[int, int]]:
    """Return consecutive windows of at most ten years, in date order (bcbSgs.R3)."""
    out: list[tuple[int, int]] = []
    first = start
    while True:
        last = ten_years_later(first) - 1
        if last >= end:
            out.append((first, end))
            return out
        out.append((first, last))
        first = last + 1


def _brazilian(day: int) -> str:
    """Return a day in the dd/MM/yyyy form the API reads (bcbSgs.R4)."""
    date = dt.date.fromordinal(day)
    return f"{date.day:02d}/{date.month:02d}/{date.year:04d}"


def _point_of(fn: str, item: object) -> SeriesPoint:
    """Return one object of a reply (bcbSgs.R5), or raise upstream."""
    record = object_of(fn, item)
    data = record.get("data")
    valor = record.get("valor")
    match = _REPLY_DATE.fullmatch(data) if isinstance(data, str) else None
    if match is None or not isinstance(valor, str) or _DECIMAL.fullmatch(valor) is None:
        raise mismatch(fn)
    date = f"{match['year']}-{match['month']}-{match['day']}"
    if parse_day(date) is None:
        raise mismatch(fn)
    return SeriesPoint(date, valor)


def _window_points(client: Client, path: str) -> list[SeriesPoint]:
    """Return the points of one window. A 404 with an `erro` object means none (bcbSgs.R6, R7)."""
    reply = get(client, path)
    body = json_of(reply.text)
    if reply.status == NOT_FOUND_STATUS:
        erro = cast("dict[str, object]", body).get("erro") if isinstance(body, dict) else None
        if isinstance(erro, dict):  # a list is not this answer (R6)
            return []
        msg = f"{client.fn}: HTTP 404"
        raise BrasilInterfaceApiError(ApiErrorKind.NOT_FOUND, client.fn, msg, rule="bcbSgs.R7")
    return [_point_of(client.fn, item) for item in items_of(client.fn, body)]


def _series(client: Client, code: int, start_date: str, end_date: str) -> list[SeriesPoint]:
    """Return the points of series `code` in the range, for the public function of `client`."""
    fn = client.fn
    if type(code) is not int or not 1 <= code <= _MAX_SAFE_INTEGER:
        raise bad_argument(fn, "code", "bcbSgs.R1", "code must be 1 or more")
    start = _day_of(fn, start_date)
    end = _day_of(fn, end_date)
    if start > end:
        raise bad_argument(fn, "startDate", "bcbSgs.R2", "startDate is after endDate")
    points: list[SeriesPoint] = []
    for first, last in _windows(start, end):
        query = f"dataInicial={_brazilian(first)}&dataFinal={_brazilian(last)}"
        path = f"/dados/serie/bcdata.sgs.{code}/dados?formato=json&{query}"
        points += _window_points(client, path)
    return sorted(points, key=lambda p: p.date)


def get_series(
    code: int,
    start_date: str,
    end_date: str,
    /,
    *,
    base_url: str | None = None,
    timeout: float = 10,
    user_agent: str | None = None,
) -> list[SeriesPoint]:
    """Return the points from `start_date` to `end_date`, both included, in date order."""
    client = client_of("bcbSgs.getSeries", _BASE_URL, base_url, timeout, user_agent)
    return _series(client, code, start_date, end_date)


def selic(
    start_date: str,
    end_date: str,
    /,
    *,
    base_url: str | None = None,
    timeout: float = 10,
    user_agent: str | None = None,
) -> list[SeriesPoint]:
    """Return the daily Selic rate (SGS 11, % a.d.) from `start_date` to `end_date` (bcbSgs.R11)."""
    client = client_of("bcbSgs.selic", _BASE_URL, base_url, timeout, user_agent)
    return _series(client, 11, start_date, end_date)


def ipca(
    start_date: str,
    end_date: str,
    /,
    *,
    base_url: str | None = None,
    timeout: float = 10,
    user_agent: str | None = None,
) -> list[SeriesPoint]:
    """Return the monthly IPCA change (SGS 433, "Var. % mensal") between two dates (bcbSgs.R12)."""
    client = client_of("bcbSgs.ipca", _BASE_URL, base_url, timeout, user_agent)
    return _series(client, 433, start_date, end_date)


def cdi(
    start_date: str,
    end_date: str,
    /,
    *,
    base_url: str | None = None,
    timeout: float = 10,
    user_agent: str | None = None,
) -> list[SeriesPoint]:
    """Return the daily CDI rate (SGS 12, in % a.d.) between two dates (bcbSgs.R13)."""
    client = client_of("bcbSgs.cdi", _BASE_URL, base_url, timeout, user_agent)
    return _series(client, 12, start_date, end_date)
