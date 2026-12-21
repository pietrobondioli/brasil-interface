"""Reference evaluator for boleto.parse and boleto.getInfo (domains/boleto/rules.pt-br.md).

Validity comes from the contract's descriptors through `status` (descriptor.py); this module adds
what descriptors cannot say: LD to barcode, field extraction (the contract's `extract`) and the
due-date factor (boleto.R19, R20, R23).
"""
import datetime as dt
import re

from norm import Err

BASE = dt.date(1997, 10, 7)    # factor 0 (boleto.R18)
RESTART = dt.date(2025, 2, 22)  # factor 1000 again (boleto.R19)
CYCLE = 9000


def due_date(factor, as_of):
    days = lambda d: (d - BASE).days
    if as_of is None:  # the cycle that starts on 2025-02-22
        n = days(RESTART) + (factor - days(RESTART)) % CYCLE
    else:  # the date with this factor in (asOf - 4500, asOf + 4500]
        lo = days(as_of) - CYCLE // 2 + 1
        n = lo + (factor - lo) % CYCLE
    try:
        return (BASE + dt.timedelta(days=n)).isoformat()
    except OverflowError:  # boleto.R19: outside years 0001 to 9999, which only an asOf near an end can cause
        raise Err("invalid_argument") from None


def barcode(s):
    if len(s) == 48:
        return s[0:11] + s[12:23] + s[24:35] + s[36:47]
    if len(s) == 47:
        return s[0:4] + s[32] + s[33:47] + s[4:9] + s[10:20] + s[21:31]
    return s


def as_of(opts):
    a = opts.get("asOf")
    if a is None:
        return None
    if not isinstance(a, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", a):
        raise Err("invalid_argument")
    try:
        return dt.date.fromisoformat(a)
    except ValueError:
        raise Err("invalid_argument") from None


def get_info(contract, s, ref):
    bc = barcode(s)
    ex = contract["functions"]["getInfo"]["extract"]
    pos = lambda f: "".join(bc[i - 1] for i in f["positions"])
    if bc[0] == "8":
        x = ex["arrecadacao"]
        seg, kind = pos(x["segment"]), pos(x["valueType"])
        six = seg == "6"
        value = pos(x["amount"])
        cents = int(value) if kind in x["amount"]["when"]["valueType"] else None
        return {"type": "arrecadacao", "bankCode": None, "currency": None, "dueDate": None,
                "amount": None if cents is None else f"{cents // 100}.{cents % 100:02d}",
                "freeField": pos(x["freeField"]["segment6"] if six else x["freeField"]),
                "segment": seg, "valueType": kind, "reference": None if cents is not None else value,
                "companyId": pos(x["companyId"]["segment6"] if six else x["companyId"])}
    x = ex["bancario"]
    if pos(x["bankCode"]) == x["hold"]["bankCode"]:
        raise Err(x["hold"]["error"])
    factor = int(pos(x["dueDate"]["factor"]))
    if factor and not 1000 <= factor <= 9999:
        raise Err("invalid_input")
    cents = int(pos(x["amount"]))
    return {"type": "bancario", "bankCode": pos(x["bankCode"]), "currency": pos(x["currency"]),
            "dueDate": due_date(factor, ref) if factor else None, "amount": f"{cents // 100}.{cents % 100:02d}",
            "freeField": pos(x["freeField"]), "segment": None, "valueType": None, "reference": None, "companyId": None}


def answer(contract, case, status):
    """status(op, value) -> (canonical or None, None | "shape" | "digit") from the contract's descriptors."""
    op = case["fn"].split(".")[1]
    opts = case.get("options") or {}
    try:
        if op == "parse":
            s, bad = status(op, case["args"][0], full=False)
            if bad or len(s) not in contract["functions"]["parse"]["lengths"]:
                raise Err("invalid_input")
            return {"returns": s}
        if op == "getInfo":
            ref = as_of(opts)
            s, bad = status(op, case["args"][0])
            if bad:
                raise Err("invalid_input" if bad == "shape" else "invalid_check_digit")
            return {"returns": get_info(contract, s, ref)}
    except Err as e:
        return {"error": {"kind": e.kind}}
    return None
