"""Reference evaluator for date.isHoliday and date.getHolidays over the contract's holiday table (DEC-73)."""
import datetime as dt
import re

from norm import Err, uf as norm_uf


def easter(y):
    """date.R11: Meeus/Jones/Butcher, step by step as in the contract's custom descriptor."""
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    return dt.date(y, (h + l - 7 * m + 114) // 31, (h + l - 7 * m + 114) % 31 + 1)


def easter_gauss(y):
    """Independent cross-check of easter() (Gauss, Gregorian)."""
    a, b, c = y % 19, y % 4, y % 7
    k, p, q = y // 100, (13 + 8 * (y // 100)) // 25, y // 400
    m = (15 - p + k - q) % 30
    n = (4 + k - q) % 7
    d = (19 * a + m) % 30
    e = (2 * b + 4 * c + 6 * d + n) % 7
    if d == 29 and e == 6:
        return dt.date(y, 4, 19)
    if d == 28 and e == 6 and (11 * m + 11) % 30 < 19:
        return dt.date(y, 4, 18)
    return dt.date(y, 3, 22 + d + e) if 22 + d + e <= 31 else dt.date(y, 4, d + e - 9)


def rule_date(rule, year):
    """The date a row's rule gives in a year; None for a held row."""
    if rule == "hold":
        return None
    if rule == "date.R13":  # SC 25/11: a weekday moves to the following Sunday
        d = dt.date(year, 11, 25)
        return d + dt.timedelta(days=6 - d.weekday()) if d.weekday() < 5 else d
    m = re.fullmatch(r"easter([+-])(\d+)", rule)
    if m:
        return easter(year) + dt.timedelta(days=int(m.group(2)) * (1 if m.group(1) == "+" else -1))
    m = re.fullmatch(r"(\d{2})-(\d{2})", rule)
    if m:
        return dt.date(year, int(m.group(1)), int(m.group(2)))
    raise ValueError(f"unknown holiday rule {rule}")


def iso_date(s):
    """C-SIG-10: YYYY-MM-DD that exists, else None."""
    if not isinstance(s, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", s):
        return None
    try:
        return dt.date.fromisoformat(s)
    except ValueError:
        return None


def rows(contract):
    t = contract["data"]["holidays"]
    return [dict(zip(t["columns"], r)) for r in t["rows"]]


def in_force(row, d):
    vf, vu = row["validFrom"], row["validUntil"]
    return not (vf and d < dt.date.fromisoformat(vf)) and not (vu and d > dt.date.fromisoformat(vu))


def scope(contract, opts):
    """Rows for the call: national, plus the uf option's rows. A UF with a held row raises unsupported (date.R7)."""
    u = None
    if opts.get("uf") is not None:
        u = norm_uf(opts["uf"])
    table = rows(contract)
    if u and any(r["uf"] == u and r["answer"] == "unsupported" for r in table):
        raise Err("unsupported")
    return [r for r in table if r["answer"] == "holiday" and (r["uf"] == "BR" or r["uf"] == u)]


def is_holiday(contract, value, opts):
    rs = scope(contract, opts)  # options are checked before the value (DEC-70)
    d = iso_date(value)
    return d is not None and any(rule_date(r["rule"], d.year) == d and in_force(r, d) for r in rs)


def get_holidays(contract, year, opts):
    rs = scope(contract, opts)  # options first (C-SIG-12)
    if not isinstance(year, int) or isinstance(year, bool) or not 1 <= year <= 9999:
        raise Err("invalid_argument")
    out = []
    for r in rs:
        d = rule_date(r["rule"], year)
        if d and d.year == year and in_force(r, d):
            out.append({"date": d.isoformat(), "name": r["name"], "scope": r["uf"]})
    return sorted(out, key=lambda h: (h["date"], h["scope"], h["name"]))


def answer(contract, case):
    op = case["fn"].split(".")[1]
    opts = case.get("options") or {}
    try:
        if op == "isHoliday":
            return {"returns": is_holiday(contract, case["args"][0], opts)}
        if op == "getHolidays":
            return {"returns": get_holidays(contract, case["args"][0], opts)}
    except Err as e:
        return {"error": {"kind": e.kind}}
    return None


def self_check():
    """Errors if the two Easter algorithms disagree or a known date is wrong."""
    errs = [f"date.R11: Meeus and Gauss differ in {y}" for y in range(1583, 4100) if easter(y) != easter_gauss(y)]
    for y, want in ((2024, "2024-03-31"), (2025, "2025-04-20"), (2026, "2026-04-05"), (2027, "2027-03-28")):
        if easter(y).isoformat() != want:
            errs.append(f"date.R11: Easter {y} is {easter(y)}, expected {want}")
    return errs
