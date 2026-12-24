"""Reference answer for phone.format (domains/phone/rules.pt-br.md, R1, R2, R4, R5 and R10).

The rules are prose, so no descriptor runs them. R3 (the area code table) is not checked: format is
shape only (C-SIG-2).
The subscriber rules are the ones in force today; the 2027 column of R4 and R5 is not implemented.
"""

import re
from typing import Any

from norm import CAP, RefError, is_digits, trim

SEPARATORS = re.compile(r"[()\- ]")  # phone.R2: `(`, `)`, `-` and the space
FIXED_FIRST = "23456"  # phone.R5: an 8-digit subscriber starts with 2 to 6
MOBILE_FIRST = "789"  # phone.R4: a 9-digit subscriber starts with 7, 8 or 9
FIXED_LENGTH = 10  # phone.R1: DDD and an 8-digit subscriber
MOBILE_LENGTH = 11  # phone.R1: DDD and a 9-digit subscriber


def answer(case: dict[str, Any]) -> dict[str, object]:
    """Answer one phone.format case with `returns`, or with the error kind it raises."""
    try:
        return {"returns": format_of(case["args"][0])}
    except RefError as e:
        return {"error": {"kind": e.kind}}


def format_of(raw: object) -> str:
    """phone.format: `DD NNNN-NNNN` for a fixed number, `DD NNNNN-NNNN` for a mobile one (R10)."""
    if not isinstance(raw, str) or len(raw) > CAP:  # C-NORM-8, counted before trim
        raise RefError(kind="invalid_input")
    s = SEPARATORS.sub("", trim(raw))
    if not is_digits(s) or len(s) not in (FIXED_LENGTH, MOBILE_LENGTH):  # phone.R1, phone.R2
        raise RefError(kind="invalid_input")
    area, subscriber = s[:2], s[2:]
    if len(s) == FIXED_LENGTH:
        if subscriber[0] not in FIXED_FIRST:  # phone.R5
            raise RefError(kind="invalid_input")
        return f"{area} {subscriber[:4]}-{subscriber[4:]}"
    if subscriber[0] not in MOBILE_FIRST:  # phone.R4
        raise RefError(kind="invalid_input")
    return f"{area} {subscriber[:5]}-{subscriber[5:]}"
