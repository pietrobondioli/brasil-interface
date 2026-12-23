# Copyright 2023-2026 Pietro Bondioli
"""Holidays of Brazil and of its UFs, by date (date.R1 to R14). Days are ISO dates (C-SIG-10)."""

import datetime as dt
from dataclasses import dataclass
from typing import Final

from brasil_interface._data import DATE_HOLIDAYS, DateHolidaysRow
from brasil_interface._isodate import iso_date, parse_day, weekday
from brasil_interface._uf import uf_of
from brasil_interface.errors import BrasilInterfaceError, ErrorKind, bad_argument
from brasil_interface.number import convert_to_words as number_words

__all__ = [
    "Holiday",
    "convert_to_words",
    "get_holidays",
    "is_holiday",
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
