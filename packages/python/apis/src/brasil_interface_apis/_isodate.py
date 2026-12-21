# Copyright 2023-2026 Pietro Bondioli
"""Calendar days as whole numbers, proleptic Gregorian, day 1 is 0001-01-01 (C-SIG-10)."""

import datetime as dt
import re
from typing import Final

ISO: Final = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
LAST: Final = dt.date.max.toordinal()


def parse_day(value: object) -> int | None:
    """Return the day of a value, or None when it is not the ISO date of a real day (C-SIG-10)."""
    if not isinstance(value, str) or ISO.fullmatch(value) is None:
        return None
    try:
        return dt.date.fromisoformat(value).toordinal()
    except ValueError:
        return None


def ten_years_later(day: int) -> int:
    """Return the same day ten years later, 29 February gives 1 March. Past 9999: LAST plus one."""
    date = dt.date.fromordinal(day)
    if date.year + 10 > dt.MAXYEAR:
        return LAST + 1
    try:
        return date.replace(year=date.year + 10).toordinal()
    except ValueError:
        return dt.date(date.year + 10, 3, 1).toordinal()
