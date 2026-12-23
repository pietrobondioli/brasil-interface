"""Reference evaluator for boleto.parse, getInfo, format and generate (domains/boleto/rules.pt-br.md).

Validity comes from the contract's descriptors through `status` (descriptor.py); this module adds
what descriptors cannot say: LD to barcode, field extraction (the contract's `extract`), the LD mask
(boleto.R24, R25) and the due-date factor (boleto.R19, R20, R23). generate answers one fixed valid
barcode: the property check only needs a valid value, and the randomness is checked by each language.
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
BARCODE = 44  # the digits of a barcode
NINE, TEN = 9, 10
# boleto.R4 DAC valid, bancário (first digit 0): the value `generate` answers
GENERATED = "00196100000000123450000001234567890123456789"


def dv_mod10(s: str) -> int:
    """boleto.A2 / A3: mod 10, weights 2 and 1 from the right, a product above 9 adds its digits."""
    total = 0
    for i, ch in enumerate(reversed(s)):
        p = int(ch) * (2 if i % 2 == 0 else 1)
        total += p - NINE if p > NINE else p
    return (TEN - total % TEN) % TEN


def dv_mod11_a(s: str) -> int:
    """boleto.A4 (arrecadacao, M11-A): weights 2 to 9 from the right; remainder 0 or 1 gives 0, 10 gives 1."""
    r = sum(int(ch) * (2 + i % 8) for i, ch in enumerate(reversed(s))) % 11
    return 0 if r in (0, 1) else 1 if r == TEN else 11 - r


def ld_of(s: str) -> str:
    """boleto.R24, R25: the masked digitable line of a 44-digit barcode. The DVs are computed, not checked."""
    if s[0] != "8":
        fields = [f + str(dv_mod10(f)) for f in (s[0:4] + s[19:24], s[24:34], s[34:44])]
        parts = [f"{f[:5]}.{f[5:]}" for f in fields]
        return f"{parts[0]} {parts[1]} {parts[2]} {s[4]} {s[5:19]}"
    dv = dv_mod10 if s[2] in "67" else dv_mod11_a
    blocks = (s[0:11], s[11:22], s[22:33], s[33:44])
    return " ".join(f"{block}-{dv(block)}" for block in blocks)


def format_value(status: Callable[..., tuple[str, str | None]], arg: object) -> str:
    """boleto.format: the LD of a 44-digit barcode. An arrecadacao identifier outside 6 to 9 is invalid_input."""
    s, bad = status("format", arg, full=False)
    if bad or len(s) != BARCODE or (s[0] == "8" and s[2] not in "6789"):
        raise RefError(kind="invalid_input")
    return ld_of(s)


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
        if op == "format":
            return {"returns": format_value(status, case["args"][0])}
        if op == "generate":
            return {"returns": ld_of(GENERATED) if opts.get("formatted") else GENERATED}
    except RefError as e:
        return {"error": {"kind": e.kind}}
    return None
