# Copyright 2023-2026 Pietro Bondioli
"""Calendar days as whole numbers: proleptic Gregorian ordinals, day 1 is 0001-01-01 (C-SIG-10)."""

import datetime as dt
import re
from typing import Final

ISO: Final = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
FIRST: Final = dt.date.min.toordinal()
LAST: Final = dt.date.max.toordinal()


def day_of(iso: str) -> int:
    """Return the day of an ISO date known to exist."""
    return dt.date.fromisoformat(iso).toordinal()


def iso_date(day: int) -> str:
    """Return the ISO date of a day in years 0001 to 9999."""
    return dt.date.fromordinal(day).isoformat()


def parse_day(value: object) -> int | None:
    """Return the day of a value, or None when it is not the ISO date of a real day (C-SIG-10)."""
    if not isinstance(value, str) or ISO.fullmatch(value) is None:
        return None
    try:
        return day_of(value)
    except ValueError:
        return None


def weekday(day: int) -> int:
    """Return 0 for Sunday to 6 for Saturday."""
    return dt.date.fromordinal(day).isoweekday() % 7
