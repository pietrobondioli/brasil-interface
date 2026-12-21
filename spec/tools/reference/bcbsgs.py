"""Reference client for bcbSgs.getSeries (domains/bcbSgs/rules.pt-br.md), run against recorded fixtures."""
import datetime as dt
import re

from norm import Err
from network import base_url, get


def iso(s):
    if not isinstance(s, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", s):
        raise Err("invalid_input")
    try:
        return dt.date.fromisoformat(s)
    except ValueError:
        raise Err("invalid_input") from None


def ten_years_later(d):
    try:
        return d.replace(year=d.year + 10)
    except ValueError:  # 29 February: the window ends the day before 1 March
        return dt.date(d.year + 10, 3, 1)


def windows(start, end):
    """bcbSgs.R3: consecutive windows of at most 10 years, in date order."""
    out = []
    while end.year - start.year >= 10 and ten_years_later(start) <= end:  # never past year 9999
        last = ten_years_later(start) - dt.timedelta(days=1)
        out.append((start, last))
        start = last + dt.timedelta(days=1)
    return out + [(start, end)]


def dmy(d):
    return f"{d.day:02d}/{d.month:02d}/{d.year:04d}"  # strftime does not pad years below 1000


def points(body):
    """bcbSgs.R5: [{data, valor}] -> [{date, value}]; any other shape is upstream."""
    if not isinstance(body, list):
        raise Err("upstream")
    out = []
    for p in body:
        if not isinstance(p, dict) or not isinstance(p.get("data"), str) or not isinstance(p.get("valor"), str):
            raise Err("upstream")
        if not re.fullmatch(r"-?[0-9]+(\.[0-9]+)?", p["valor"]):
            raise Err("upstream")
        d, m, y = p["data"].split("/")
        out.append({"date": f"{y}-{m}-{d}", "value": p["valor"]})
    return out


def get_series(contract, http, code, start, end, opts):
    base = base_url(opts, "https://api.bcb.gov.br")  # options first (C-SIG-12)
    if not isinstance(code, int) or isinstance(code, bool) or not 1 <= code < 2**53:
        raise Err("invalid_argument")
    a, b = iso(start), iso(end)
    if a > b:
        raise Err("invalid_argument")
    req = contract["functions"]["getSeries"]["request"]
    out = []
    for w0, w1 in windows(a, b):
        query = {"formato": "json", "dataInicial": dmy(w0), "dataFinal": dmy(w1)}
        url = req["url"].replace("{baseUrl}", base).replace("{code}", str(code))
        url += "?" + "&".join(f"{k}={query[k]}" for k in req["query"])
        status, body = get(http, url)
        if status == 404:
            if isinstance(body, dict) and "erro" in body:  # R6: this window has no values
                continue
            raise Err("not_found")  # R7
        out += points(body)
    return sorted(out, key=lambda p: p["date"])


def answer(contract, case, http):
    a = case["args"]
    return {"returns": get_series(contract, http, a[0], a[1], a[2], case.get("options") or {})}
