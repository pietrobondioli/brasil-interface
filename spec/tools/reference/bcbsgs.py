"""Reference client for bcbSgs.getSeries and selic (domains/bcbSgs/rules.pt-br.md), run on recorded fixtures."""

import datetime as dt
import re
from typing import Any

from network import NOT_FOUND, Http, base_url, get
from norm import JSON, RefError

WINDOW_YEARS = 10  # bcbSgs.R3
MAX_CODE = 2**53  # bcbSgs.R1: codes are below 2^53
VALOR = r"-?[0-9]+(\.[0-9]+)?"  # bcbSgs.R5: a decimal string, no exponent


def iso(s: object) -> dt.date:
    """bcbSgs.R2: an ISO date that exists, else invalid_input."""
    if not isinstance(s, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", s):
        raise RefError(kind="invalid_input")
    try:
        return dt.date.fromisoformat(s)
    except ValueError:
        raise RefError(kind="invalid_input") from None


def ten_years_later(d: dt.date) -> dt.date:
    """Return the same day ten years later, or 1 March on a 29 February."""
    try:
        return d.replace(year=d.year + WINDOW_YEARS)
    except ValueError:  # 29 February: the window ends the day before 1 March
        return dt.date(d.year + WINDOW_YEARS, 3, 1)


def windows(start: dt.date, end: dt.date) -> list[tuple[dt.date, dt.date]]:
    """bcbSgs.R3: consecutive windows of at most 10 years, in date order."""
    out: list[tuple[dt.date, dt.date]] = []
    while end.year - start.year >= WINDOW_YEARS and ten_years_later(start) <= end:  # never past year 9999
        last = ten_years_later(start) - dt.timedelta(days=1)
        out.append((start, last))
        start = last + dt.timedelta(days=1)
    return [*out, (start, end)]


def dmy(d: dt.date) -> str:
    """Format a date as dd/MM/yyyy, with the year always four digits."""
    return f"{d.day:02d}/{d.month:02d}/{d.year:04d}"  # strftime does not pad years below 1000


def points(body: JSON) -> list[dict[str, str]]:
    """bcbSgs.R5: [{data, valor}] -> [{date, value}]; any other shape is upstream."""
    if not isinstance(body, list):
        raise RefError(kind="upstream")
    out: list[dict[str, str]] = []
    for p in body:
        if not isinstance(p, dict):
            raise RefError(kind="upstream")
        data, valor = p.get("data"), p.get("valor")
        if not isinstance(data, str) or not isinstance(valor, str) or not re.fullmatch(VALOR, valor):
            raise RefError(kind="upstream")
        d, m, y = data.split("/")
        out.append({"date": f"{y}-{m}-{d}", "value": valor})
    return out


def get_series(
    req: dict[str, Any], http: Http, code: object, dates: tuple[object, object], opts: dict[str, Any]
) -> list[dict[str, str]]:
    """Return the points of series `code` between two dates, window by window."""
    base = base_url(opts, "https://api.bcb.gov.br")  # options first (C-SIG-12)
    start, end = dates
    if not isinstance(code, int) or isinstance(code, bool) or not 1 <= code < MAX_CODE:
        raise RefError(kind="invalid_argument")
    a, b = iso(start), iso(end)
    if a > b:
        raise RefError(kind="invalid_argument")
    out: list[dict[str, str]] = []
    for w0, w1 in windows(a, b):
        query = {"formato": "json", "dataInicial": dmy(w0), "dataFinal": dmy(w1)}
        url: str = req["url"].replace("{baseUrl}", base).replace("{code}", str(code))
        url += "?" + "&".join(f"{k}={query[k]}" for k in req["query"])
        status, body = get(http, url)
        if status == NOT_FOUND:
            # R6: this window has no values, and only an object in `erro` says so; a list is not that answer.
            if isinstance(body, dict) and isinstance(body.get("erro"), dict):
                continue
            raise RefError(kind="not_found")  # R7
        out += points(body)
    return sorted(out, key=lambda p: p["date"])


FIXED_CODE = {
    "bcbSgs.selic": 11,
    "bcbSgs.ipca": 433,
    "bcbSgs.cdi": 12,
}  # bcbSgs.R11 to R13: each is getSeries with a fixed code, and takes no code argument


def answer(contract: dict[str, Any], case: dict[str, Any], http: Http) -> dict[str, object]:
    """Answer one bcbSgs.getSeries or bcbSgs.selic case with `returns`, or raise the error kind."""
    a = case["args"]
    opts: dict[str, Any] = case.get("options") or {}
    fn = case["fn"]
    req = contract["functions"][fn.split(".")[1]]["request"]
    if fn in FIXED_CODE:
        return {"returns": get_series(req, http, FIXED_CODE[fn], (a[0], a[1]), opts)}
    return {"returns": get_series(req, http, a[0], (a[1], a[2]), opts)}
