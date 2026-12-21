"""Reference evaluator for boleto.parse and boleto.getInfo (domains/boleto/rules.pt-br.md).

Validity comes from the contract's descriptors through `status` (descriptor.py); this module adds
what descriptors cannot say: LD to barcode, field extraction (the contract's `extract`) and the
due-date factor (boleto.R19, R20, R23).
"""

import datetime as dt
import re
from collections.abc import Callable
from typing import Any

from norm import RefError

BASE = dt.date(1997, 10, 7)  # factor 0 (boleto.R18)
RESTART = dt.date(2025, 2, 22)  # factor 1000 again (boleto.R19)
CYCLE = 9000
FACTOR_MIN, FACTOR_MAX = 1000, 9999
LD_FULL = 48  # a digitable line of 48 digits, with its four check digits
LD_SHORT = 47  # the same line without the one check digit of the bank code block


def days_since_base(d: dt.date) -> int:
    """Days from the factor-0 date to d."""
    return (d - BASE).days


def due_date(factor: int, as_of: dt.date | None) -> str:
    """boleto.R19: the due date that a factor gives, in the cycle near `as_of`."""
    if as_of is None:  # the cycle that starts on 2025-02-22
        n = days_since_base(RESTART) + (factor - days_since_base(RESTART)) % CYCLE
    else:  # the date with this factor in (asOf - 4500, asOf + 4500]
        lo = days_since_base(as_of) - CYCLE // 2 + 1
        n = lo + (factor - lo) % CYCLE
    try:
        return (BASE + dt.timedelta(days=n)).isoformat()
    except OverflowError:  # boleto.R19: outside years 0001 to 9999, which only an asOf near an end can cause
        raise RefError(kind="invalid_argument") from None


def barcode(s: str) -> str:
    """Return the 44-digit barcode of a digitable line, from either of its two lengths."""
    if len(s) == LD_FULL:
        return s[0:11] + s[12:23] + s[24:35] + s[36:47]
    if len(s) == LD_SHORT:
        return s[0:4] + s[32] + s[33:47] + s[4:9] + s[10:20] + s[21:31]
    return s


def as_of(opts: dict[str, Any]) -> dt.date | None:
    """Return the asOf option as a date, or None when it is not given."""
    a = opts.get("asOf")
    if a is None:
        return None
    if not isinstance(a, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", a):
        raise RefError(kind="invalid_argument")
    try:
        return dt.date.fromisoformat(a)
    except ValueError:
        raise RefError(kind="invalid_argument") from None


def get_info(contract: dict[str, Any], s: str, ref: dt.date | None) -> dict[str, str | None]:
    """boleto.getInfo: the fields of a valid digitable line (or barcode), from the contract's extract."""
    bc = barcode(s)
    ex = contract["functions"]["getInfo"]["extract"]

    def pos(f: dict[str, Any]) -> str:
        """Return the canonical characters at the 1-based positions of an extract field, joined."""
        return "".join(bc[i - 1] for i in f["positions"])

    if bc[0] == "8":
        x = ex["arrecadacao"]
        seg, kind = pos(x["segment"]), pos(x["valueType"])
        six = seg == "6"
        value = pos(x["amount"])
        cents = int(value) if kind in x["amount"]["when"]["valueType"] else None
        return {
            "type": "arrecadacao",
            "bankCode": None,
            "currency": None,
            "dueDate": None,
            "amount": None if cents is None else f"{cents // 100}.{cents % 100:02d}",
            "freeField": pos(x["freeField"]["segment6"] if six else x["freeField"]),
            "segment": seg,
            "valueType": kind,
            "reference": None if cents is not None else value,
            "companyId": pos(x["companyId"]["segment6"] if six else x["companyId"]),
        }
    x = ex["bancario"]
    if pos(x["bankCode"]) == x["hold"]["bankCode"]:
        raise RefError(kind=x["hold"]["error"])
    factor = int(pos(x["dueDate"]["factor"]))
    if factor and not FACTOR_MIN <= factor <= FACTOR_MAX:
        raise RefError(kind="invalid_input")
    cents = int(pos(x["amount"]))
    return {
        "type": "bancario",
        "bankCode": pos(x["bankCode"]),
        "currency": pos(x["currency"]),
        "dueDate": due_date(factor, ref) if factor else None,
        "amount": f"{cents // 100}.{cents % 100:02d}",
        "freeField": pos(x["freeField"]),
        "segment": None,
        "valueType": None,
        "reference": None,
        "companyId": None,
    }


def parse_value(contract: dict[str, Any], status: Callable[..., tuple[str, str | None]], arg: object) -> str:
    """boleto.parse: the canonical digits of a valid value, or invalid_input."""
    s, bad = status("parse", arg, full=False)
    if bad or len(s) not in contract["functions"]["parse"]["lengths"]:
        raise RefError(kind="invalid_input")
    return s


def info_value(
    contract: dict[str, Any], status: Callable[..., tuple[str, str | None]], arg: object, opts: dict[str, Any]
) -> dict[str, str | None]:
    """boleto.getInfo: the fields of a valid value. Shape errors are invalid_input, digit errors invalid_check_digit."""
    ref = as_of(opts)
    s, bad = status("getInfo", arg)
    if bad:
        raise RefError(kind="invalid_input" if bad == "shape" else "invalid_check_digit")
    return get_info(contract, s, ref)


def answer(
    contract: dict[str, Any],
    case: dict[str, Any],
    status: Callable[..., tuple[str, str | None]],
) -> dict[str, object] | None:
    """status(op, value) -> (canonical or None, None | "shape" | "digit") from the contract's descriptors."""
    op = case["fn"].split(".")[1]
    opts: dict[str, Any] = case.get("options") or {}
    try:
        if op == "parse":
            return {"returns": parse_value(contract, status, case["args"][0])}
        if op == "getInfo":
            return {"returns": info_value(contract, status, case["args"][0], opts)}
    except RefError as e:
        return {"error": {"kind": e.kind}}
    return None
