"""Reference evaluator for date.isHoliday and date.getHolidays over the contract's holiday table (DEC-73)."""

import datetime as dt
import re
from typing import Any

from currency import int_words
from norm import JSON, RefError
from norm import uf as norm_uf

SATURDAY = 5  # weekday() of a Saturday; Monday is 0
SUNDAY = 6
MIN_YEAR, MAX_YEAR = 1, 9999
MIN_DATE, MAX_DATE = dt.date(1, 1, 1), dt.date(9999, 12, 31)  # C-SIG-10
GAUSS_MOON = 29  # Gauss: the day-of-month case of the Easter table
GAUSS_WEEK = 6
GAUSS_MARCH = 28
GAUSS_CUTOFF = 19
GAUSS_LATEST = 31


def easter(y: int) -> dt.date:
    """date.R11: Meeus/Jones/Butcher, step by step as in the contract's custom descriptor."""
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    m_term = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * m_term) // 451
    return dt.date(y, (h + m_term - 7 * m + 114) // 31, (h + m_term - 7 * m + 114) % 31 + 1)


def easter_gauss(y: int) -> dt.date:
    """Independent cross-check of easter() (Gauss, Gregorian)."""
    a, b, c = y % 19, y % 4, y % 7
    k, p, q = y // 100, (13 + 8 * (y // 100)) // 25, y // 400
    m = (15 - p + k - q) % 30
    n = (4 + k - q) % 7
    d = (19 * a + m) % 30
    e = (2 * b + 4 * c + 6 * d + n) % 7
    if d == GAUSS_MOON and e == GAUSS_WEEK:
        return dt.date(y, 4, 19)
    if d == GAUSS_MARCH and e == GAUSS_WEEK and (11 * m + 11) % 30 < GAUSS_CUTOFF:
        return dt.date(y, 4, 18)
    return dt.date(y, 3, 22 + d + e) if 22 + d + e <= GAUSS_LATEST else dt.date(y, 4, d + e - 9)


def rule_date(rule: str, year: int) -> dt.date | None:
    """Return the date a row's rule gives in a year; None for a held row."""
    if rule == "hold":
        return None
    if rule == "date.R13":  # SC 25/11: a weekday moves to the following Sunday
        d = dt.date(year, 11, 25)
        return d + dt.timedelta(days=SUNDAY - d.weekday()) if d.weekday() < SATURDAY else d
    m = re.fullmatch(r"easter([+-])(\d+)", rule)
    if m:
        return easter(year) + dt.timedelta(days=int(m.group(2)) * (1 if m.group(1) == "+" else -1))
    m = re.fullmatch(r"(\d{2})-(\d{2})", rule)
    if m:
        return dt.date(year, int(m.group(1)), int(m.group(2)))
    msg = f"unknown holiday rule {rule}"
    raise ValueError(msg)


def iso_date(s: object) -> dt.date | None:
    """C-SIG-10: YYYY-MM-DD that exists, else None."""
    if not isinstance(s, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", s):
        return None
    try:
        return dt.date.fromisoformat(s)
    except ValueError:
        return None


def rows(contract: dict[str, Any]) -> list[dict[str, Any]]:
    """Return the holiday table as one dict per row."""
    t = contract["data"]["holidays"]
    return [dict(zip(t["columns"], r, strict=True)) for r in t["rows"]]


def in_force(row: dict[str, Any], d: dt.date) -> bool:
    """Whether the row's validity dates include d."""
    vf, vu = row["validFrom"], row["validUntil"]
    return not (vf and d < dt.date.fromisoformat(vf)) and not (vu and d > dt.date.fromisoformat(vu))


def scope(contract: dict[str, Any], opts: dict[str, Any]) -> list[dict[str, Any]]:
    """Rows for the call: national, plus the uf option's rows. A UF with a held row raises unsupported (date.R7)."""
    u = None
    if opts.get("uf") is not None:
        u = norm_uf(opts["uf"])
    table = rows(contract)
    if u and any(r["uf"] == u and r["answer"] == "unsupported" for r in table):
        raise RefError(kind="unsupported")
    return [r for r in table if r["answer"] == "holiday" and (r["uf"] == "BR" or r["uf"] == u)]


def is_holiday(contract: dict[str, Any], value: object, opts: dict[str, Any]) -> bool:
    """date.isHoliday: whether the date is a holiday for the call's scope."""
    rs = scope(contract, opts)  # options are checked before the value (DEC-70)
    d = iso_date(value)
    return d is not None and any(rule_date(r["rule"], d.year) == d and in_force(r, d) for r in rs)


def get_holidays(contract: dict[str, Any], year: object, opts: dict[str, Any]) -> list[dict[str, JSON]]:
    """date.getHolidays: the year's holidays for the call's scope, by date."""
    rs = scope(contract, opts)  # options first (C-SIG-12)
    if not isinstance(year, int) or isinstance(year, bool) or not MIN_YEAR <= year <= MAX_YEAR:
        raise RefError(kind="invalid_argument")
    out: list[dict[str, JSON]] = []
    for r in rs:
        d = rule_date(r["rule"], year)
        if d and d.year == year and in_force(r, d):
            out.append({"date": d.isoformat(), "name": r["name"], "scope": r["uf"]})
    return sorted(out, key=lambda h: (h["date"], h["scope"], h["name"]))


class Calendar:
    """Business days for one scope (date.R17). Holidays are worked out once per year."""

    def __init__(self, rs: list[dict[str, Any]]) -> None:
        """Keep the holiday rules of the scope."""
        self.rs = rs
        self.years: dict[int, set[dt.date]] = {}

    def business(self, d: dt.date) -> bool:
        """Monday to Friday, and not a holiday of the scope."""
        if d.weekday() >= SATURDAY:
            return False
        if d.year not in self.years:
            found: set[dt.date] = set()
            for r in self.rs:
                x = rule_date(r["rule"], d.year)
                if x is not None and in_force(r, x):
                    found.add(x)
            self.years[d.year] = found
        return d not in self.years[d.year]


def is_business_day(contract: dict[str, Any], value: object, opts: dict[str, Any]) -> bool:
    """date.isBusinessDay: a bad date is false (C-SIG-1, DEC-260)."""
    cal = Calendar(scope(contract, opts))
    d = iso_date(value)
    return d is not None and cal.business(d)


def shift(contract: dict[str, Any], args: list[object], opts: dict[str, Any], step: int) -> dict[str, object]:
    """Give the n-th business day from the date: addBusinessDays (step 1), subBusinessDays (-1). R18, R19."""
    cal = Calendar(scope(contract, opts))  # options first (C-SIG-12)
    n = args[1]
    if isinstance(n, float) and n.is_integer():  # 1e20 is a whole number (DEC-336)
        n = int(n)
    if not isinstance(n, int) or isinstance(n, bool) or n < 0:
        raise RefError(kind="invalid_argument")
    d = iso_date(args[0])
    if d is None:
        raise RefError(kind="invalid_input")
    # Each business day is at least one day away, so n past the calendar's end is out of range.
    room = MAX_DATE.toordinal() - d.toordinal() if step > 0 else d.toordinal() - MIN_DATE.toordinal()
    if n > room:
        raise RefError(kind="out_of_range")
    o, left = d.toordinal(), n
    while left:
        o += step
        if not MIN_DATE.toordinal() <= o <= MAX_DATE.toordinal():
            raise RefError(kind="out_of_range")
        if cal.business(dt.date.fromordinal(o)):
            left -= 1
    return {"returns": dt.date.fromordinal(o).isoformat()}


def difference(contract: dict[str, Any], args: list[object], opts: dict[str, Any]) -> int:
    """date.differenceInBusinessDays: business days in (start, end], negated when end is before start (R20)."""
    cal = Calendar(scope(contract, opts))
    s, e = iso_date(args[0]), iso_date(args[1])
    if s is None or e is None:
        raise RefError(kind="invalid_input")
    lo, hi, sign = (s, e, 1) if s <= e else (e, s, -1)
    return sign * sum(cal.business(dt.date.fromordinal(o)) for o in range(lo.toordinal() + 1, hi.toordinal() + 1))


def business(op: str, contract: dict[str, Any], args: list[object], opts: dict[str, Any]) -> dict[str, object] | None:
    """Answer one business-day case, or None when `op` is not a business-day function."""
    if op == "isBusinessDay":
        return {"returns": is_business_day(contract, args[0], opts)}
    if op in ("addBusinessDays", "subBusinessDays"):
        return shift(contract, args, opts, 1 if op == "addBusinessDays" else -1)
    if op == "differenceInBusinessDays":
        return {"returns": difference(contract, args, opts)}
    return None


MONTHS = (
    "janeiro",
    "fevereiro",
    "março",
    "abril",
    "maio",
    "junho",
    "julho",
    "agosto",
    "setembro",
    "outubro",
    "novembro",
    "dezembro",
)
ISO = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


def convert_to_words(value: object) -> str:
    """date.convertToWords: the date in words (R22), or invalid_input for a value that is not an ISO date (R21)."""
    if not isinstance(value, str) or ISO.fullmatch(value) is None:
        raise RefError(kind="invalid_input")
    year, month, day = (int(part) for part in value.split("-"))
    try:
        dt.date(year, month, day)
    except ValueError as e:
        raise RefError(kind="invalid_input") from e
    first = "primeiro" if day == 1 else int_words(day, "quatorze")
    return f"{first} de {MONTHS[month - 1]} de {int_words(year, 'quatorze')}"


def answer(contract: dict[str, Any], case: dict[str, Any]) -> dict[str, object] | None:
    """Answer one date case with `returns`, or with the error kind it raises."""
    op = case["fn"].split(".")[1]
    opts: dict[str, Any] = case.get("options") or {}
    args: list[object] = case["args"]
    try:
        if op == "isHoliday":
            return {"returns": is_holiday(contract, args[0], opts)}
        if op == "getHolidays":
            return {"returns": get_holidays(contract, args[0], opts)}
        if op == "convertToWords":
            return {"returns": convert_to_words(case["args"][0])}
        return business(op, contract, args, opts)
    except RefError as e:
        return {"error": {"kind": e.kind}}
    return None


def self_check() -> list[str]:
    """Errors if the two Easter algorithms disagree or a known date is wrong."""
    errs = [f"date.R11: Meeus and Gauss differ in {y}" for y in range(1583, 4100) if easter(y) != easter_gauss(y)]
    for y, want in ((2024, "2024-03-31"), (2025, "2025-04-20"), (2026, "2026-04-05"), (2027, "2027-03-28")):
        if easter(y).isoformat() != want:
            errs.append(f"date.R11: Easter {y} is {easter(y)}, expected {want}")
    return errs
