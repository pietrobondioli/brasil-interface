# Copyright 2023-2026 Pietro Bondioli
"""Holidays of Brazil and its UFs (date.R1 to R14) and business days (R17 to R20). Dates are ISO."""

import datetime as dt
from dataclasses import dataclass
from typing import Final

from brasil_interface._data import DATE_HOLIDAYS, DateHolidaysRow
from brasil_interface._isodate import FIRST, LAST, day_of, iso_date, parse_day, weekday
from brasil_interface._uf import uf_of
from brasil_interface.errors import BrasilInterfaceError, ErrorKind, bad_argument
from brasil_interface.number import convert_to_words as number_words

__all__ = [
    "Holiday",
    "add_business_days",
    "convert_to_words",
    "difference_in_business_days",
    "get_holidays",
    "is_business_day",
    "is_holiday",
    "sub_business_days",
]

_LAST_YEAR: Final = 9999


@dataclass(frozen=True, slots=True)
class Holiday:
    """A holiday: its ISO date, its name, and the scope it is in (`BR` or a UF)."""

    date: str
    name: str
    scope: str


def _day_in(year: int, month: int, day: int) -> int:
    return dt.date(year, month, day).toordinal()


def _easter(year: int) -> int:
    """Return the day of Easter Sunday (date.R11: Meeus, Jones and Butcher)."""
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    el = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * el) // 451
    n = h + el - 7 * m + 114
    return _day_in(year, n // 31, n % 31 + 1)


def _day_of_rule(rule: str, year: int) -> int:
    """Return the day a row's rule gives in a year: `MM-DD`, `easter+n`, or date.R13."""
    if rule.startswith("easter"):
        return _easter(year) + int(rule[len("easter") :])
    if rule == "date.R13":
        # SC, 25 November: a weekday moves to the next Sunday.
        day = _day_in(year, 11, 25)
        w = weekday(day)
        return day if w in (0, 6) else day + 7 - w
    return _day_in(year, int(rule[:2]), int(rule[3:]))


def _date_of(row: DateHolidaysRow, year: int) -> str | None:
    """Return the date a row gives in a year, or None if its law is not in force (date.R5)."""
    date = iso_date(_day_of_rule(row.rule, year))
    if (row.valid_from or date) <= date <= (row.valid_until or date):
        return date
    return None


def _rows_for(fn: str, uf: str | None) -> list[DateHolidaysRow]:
    """Return the national and UF holiday rows. A UF with a row on hold is unsupported (date.R7)."""
    scope = "BR" if uf is None else uf_of(fn, uf)
    rows = [row for row in DATE_HOLIDAYS if row.uf in ("BR", scope)]
    if any(row.answer == "unsupported" for row in rows):
        msg = f"{fn}: the holidays of {scope} are on hold"
        raise BrasilInterfaceError(ErrorKind.UNSUPPORTED, fn, msg, rule="date.R7")
    return [row for row in rows if row.answer == "holiday"]


def _holiday(row: DateHolidaysRow, year: int) -> Holiday | None:
    date = _date_of(row, year)
    if date is None or row.name is None:
        return None
    return Holiday(date, row.name, row.uf)


def is_holiday(date: str, *, uf: str | None = None) -> bool:
    """Return whether an ISO date is a holiday nationally, or in the UF (date.R1 to R7)."""
    rows = _rows_for("date.isHoliday", uf)
    day = parse_day(date)
    return day is not None and any(_date_of(row, int(date[:4])) == iso_date(day) for row in rows)


def get_holidays(year: int, *, uf: str | None = None) -> list[Holiday]:
    """Return the holidays of a year, nationally or in the UF, by date then scope."""
    fn = "date.getHolidays"
    rows = _rows_for(fn, uf)
    if type(year) is not int or not 1 <= year <= _LAST_YEAR:
        raise bad_argument(fn, "year", "date.R16", "year must be 1 to 9999")
    found = (_holiday(row, year) for row in rows)
    return sorted(
        (h for h in found if h is not None),
        key=lambda h: (h.date, h.scope, h.name),
    )


class _Calendar:
    """The business days of one scope (date.R17). Holidays are read once per year (DEC-261)."""

    def __init__(self, rows: list[DateHolidaysRow]) -> None:
        self._rows = rows
        self._years: dict[int, set[int]] = {}

    def business(self, day: int) -> bool:
        """Monday to Friday, and not a holiday of the scope."""
        if weekday(day) in (0, 6):
            return False
        year = dt.date.fromordinal(day).year
        if year not in self._years:
            dates = (_date_of(row, year) for row in self._rows)
            self._years[year] = {day_of(d) for d in dates if d is not None}
        return day not in self._years[year]


def _out_of_range(fn: str, rule: str) -> BrasilInterfaceError:
    msg = f"{fn}: the result is outside 0001-01-01 to 9999-12-31"
    return BrasilInterfaceError(ErrorKind.OUT_OF_RANGE, fn, msg, rule=rule)


def is_business_day(date: str, *, uf: str | None = None) -> bool:
    """Return whether an ISO date is a business day: Monday to Friday, not a holiday (date.R17).

    A value that is not a date gives False (C-SIG-1, DEC-260). A bad UF raises, as is_holiday does.
    """
    calendar = _Calendar(_rows_for("date.isBusinessDay", uf))
    day = parse_day(date)
    return day is not None and calendar.business(day)


def _walk(date: str, n: int, uf: str | None, step: int) -> str:
    """Walk n business days, forward for step 1 and back for -1. n is checked first (C-SIG-12)."""
    fn, rule = (
        ("date.addBusinessDays", "date.R18") if step > 0 else ("date.subBusinessDays", "date.R19")
    )
    calendar = _Calendar(_rows_for(fn, uf))
    if type(n) is not int or n < 0:
        raise bad_argument(fn, "n", rule, "n must be a whole number, 0 or more")
    day = parse_day(date)
    if day is None:
        msg = f"{fn}: the date is not a real day"
        raise BrasilInterfaceError(ErrorKind.INVALID_INPUT, fn, msg, rule="date.R2")
    # Each business day is at least one day away: more days than are left is out of range (DEC-261).
    room = LAST - day if step > 0 else day - FIRST
    if n > room:
        raise _out_of_range(fn, rule)
    cur, left = day, n
    while left:
        cur += step
        if not FIRST <= cur <= LAST:
            raise _out_of_range(fn, rule)
        if calendar.business(cur):
            left -= 1
    return iso_date(cur)


def add_business_days(date: str, n: int, *, uf: str | None = None) -> str:
    """Return the n-th business day after the date; n = 0 returns the date (date.R18)."""
    return _walk(date, n, uf, 1)


def sub_business_days(date: str, n: int, *, uf: str | None = None) -> str:
    """Return the n-th business day before the date; n = 0 returns the date (date.R19)."""
    return _walk(date, n, uf, -1)


def difference_in_business_days(start_date: str, end_date: str, *, uf: str | None = None) -> int:
    """Count the business days after start_date up to and including end_date (date.R20).

    When end_date is before start_date, the count is negative.
    """
    fn = "date.differenceInBusinessDays"
    calendar = _Calendar(_rows_for(fn, uf))
    start, end = parse_day(start_date), parse_day(end_date)
    if start is None or end is None:
        msg = f"{fn}: a date is not a real day"
        raise BrasilInterfaceError(ErrorKind.INVALID_INPUT, fn, msg, rule="date.R2")
    lo, hi = (start, end) if start <= end else (end, start)
    count = sum(1 for day in range(lo + 1, hi + 1) if calendar.business(day))
    return count if start <= end else -count


_MONTHS: Final = (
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


def convert_to_words(value: str) -> str:
    """Write an ISO date out in words, as 2024-03-02 is in date.R22.

    Raises invalid_input for a value that is not an existing ISO date (date.R21).
    """
    fn = "date.convertToWords"
    if parse_day(value) is None:
        msg = f"{fn}: value is not an ISO date"
        raise BrasilInterfaceError(ErrorKind.INVALID_INPUT, fn, msg, rule="date.R21")
    day = "primeiro" if int(value[8:]) == 1 else number_words(value[8:])
    month = _MONTHS[int(value[5:7]) - 1]
    return f"{day} de {month} de {number_words(value[:4])}"
