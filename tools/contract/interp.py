"""Contract interpreter: runs isValid, parse, format and generate from contract.json alone.

The pilot domains (reference.DOMAINS) go to the spec's own evaluator instead.

It proves a contract is complete: if a case needs knowledge that is not in the
contract (prose tables, custom descriptors), the interpreter says so instead of
guessing. It is a spec tool and a second oracle next to the Lean model; no
library may import it. Stdlib only.
"""

import json
import random
from collections.abc import Sequence
from pathlib import Path
from typing import Any, cast

from tools.contract import reference

type Obj = dict[str, Any]  # one JSON object of a contract, read as is

ROOT = Path(__file__).resolve().parents[2]
DIGITS = "0123456789"
UPPER = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
# C-NORM-2: Unicode White_Space, listed so no platform trim is involved.
WHITE_SPACE = frozenset(
    chr(c)
    for c in (
        *range(0x09, 0x0E),
        0x20,
        0x85,
        0xA0,
        0x1680,
        *range(0x2000, 0x200B),
        0x2028,
        0x2029,
        0x202F,
        0x205F,
        0x3000,
    )
)
CAP = 256  # C-NORM-8, counted in code points here (see feedback F4)


class NotInContractError(Exception):
    """The contract does not hold enough to answer; the answer lives in prose or Lean."""


class Error(Exception):
    """A library error. `kind` is one of the spec's error kinds (C-ERR-4)."""

    def __init__(self, kind: str) -> None:
        """Keep the kind as the message and as the `kind` attribute."""
        super().__init__(kind)
        self.kind = kind


def contract_path(domain: str) -> Path:
    """Return the contract.json of a domain."""
    return ROOT / "spec/domains" / domain / "contract.json"


def load(domain: str) -> Obj:
    """Parse the contract.json of a domain."""
    return json.loads(contract_path(domain).read_text())


def alphabet(name: str | list[str]) -> str:
    """Return the characters of a named alphabet, or the joined list of an explicit one."""
    if isinstance(name, str):
        return {"digits": DIGITS, "alnum-upper": DIGITS + UPPER}[name]
    return "".join(name)


def trim(s: str) -> str:
    """Strip Unicode White_Space from both ends of `s`."""
    a, b = 0, len(s)
    while a < b and s[a] in WHITE_SPACE:
        a += 1
    while b > a and s[b - 1] in WHITE_SPACE:
        b -= 1
    return s[a:b]


def strip_separators(n: Obj, s: str) -> str:
    """Remove the separators anywhere (C-NORM-3), or only where the mask prints them (DEC-292, DEC-297)."""
    if n.get("separatorsAt") == "mask":
        mask = n["mask"]
        if len(s) != len(mask) or any(m not in ("d", c) for c, m in zip(s, mask, strict=True)):
            return s
        return "".join(c for c, m in zip(s, mask, strict=True) if m == "d")
    return "".join(c for c in s if c not in n["separators"])


def normalise(n: Obj, value: object) -> str:
    """C-NORM-1..8 for one domain. Returns the canonical form, or raises Error(invalid_input)."""
    if not isinstance(value, str) or len(value) > CAP:
        raise Error(kind="invalid_input")
    s = strip_separators(n, trim(value))
    printed = n.get("printed")  # DEC-122, DEC-244: the printed separator counts only at its printed places
    if printed:
        places = printed["after"] if isinstance(printed["after"], list) else [printed["after"]]
        dots = [i for i, c in enumerate(s) if c == printed["separator"]]
        complete = len(s) - len(dots) in n["length"]  # a complete value carries every printed separator
        if any(i not in places for i in dots) or (complete and dots and dots != places):
            raise Error(kind="invalid_input")
        s = s.replace(printed["separator"], "")
    if n.get("case") == "upper":
        s = "".join(chr(ord(c) - 32) if "a" <= c <= "z" else c for c in s)
    alpha = alphabet(n["alphabet"])
    if len(s) not in n["length"] or any(c not in alpha for c in s):
        raise Error(kind="invalid_input")
    for span, kind in n.get("positionAlphabet", {}).items():
        a, _, b = span.partition("-")
        if any(c not in alphabet(kind) for c in s[int(a) - 1 : int(b or a)]):
            raise Error(kind="invalid_input")
    pad = n.get("padding")
    if pad and len(s) in pad["from"]:
        s = s.rjust(pad["to"], "0")
    return s


def char_value(c: str, how: str) -> int:
    """Return the value of one check character: its digit, or its code minus `ord("0")`."""
    return int(c) if how == "digit" else ord(c) - 48


def weights(d: Obj, n: int) -> list[int]:
    """Return the weights of `n` inputs: an explicit list, or a cycle read from the left or the right."""
    w = d["weights"]
    if isinstance(w, list):
        return cast("list[int]", w)
    out = [w["cycle"][i % len(w["cycle"])] for i in range(n)]
    return out[::-1] if w["from"] == "right" else out


def _check_weighted_sum(d: Obj) -> None:
    """Raise NotInContractError for a descriptor that only Lean can run."""
    if d["type"] != "weighted-sum":
        msg = f"descriptor type {d['type']} ({d.get('lean')}) is only executable in Lean"
        raise NotInContractError(msg)


def accepted(d: Obj, s: str, mode: str | None) -> list[str]:
    """Return the characters accepted at `d.target` (generators take `strict`, or the first of a list)."""
    _check_weighted_sum(d)
    xs = [char_value(s[p - 1], d["charValue"]) for p in d["inputs"]]
    prods = [x * w for x, w in zip(xs, weights(d, len(xs)), strict=True)]
    if d.get("productTransform") == "digit-sum":
        prods = [sum(map(int, str(p))) for p in prods]
    total, m = sum(prods), d["modulus"]
    v = {
        "remainder": total % m,
        "complement": m - total % m,
        "times10-remainder": (total * 10) % m,
        "complement-mod": (m - total % m) % m,
    }[d["value"]]
    table: Obj = dict(d.get("map", {}))
    for cond in d.get("mapWhen", []):
        if "".join(s[p - 1] for p in cond["if"]["positions"]) in cond["if"]["in"]:
            table.update(cond["map"])
            break
    out: str | Obj | list[str] = table.get(str(v), str(v))
    if isinstance(out, dict):
        out = out[mode] if mode else out["strict"]
    return [out] if isinstance(out, str) else list(out)


def descriptors(c: Obj) -> list[Obj]:
    """Return the check-digit descriptors of a contract, sorted by target."""
    ds = [r["descriptor"] for r in c["rules"] if "descriptor" in r]
    for d in ds:
        _check_weighted_sum(d)
    return sorted(ds, key=lambda d: d["target"])


def check_options(fn: Obj, options: Obj) -> Obj:
    """Check the options of a call against the function's spec and fill in the defaults."""
    spec = {o["name"]: o for o in fn.get("options", [])}
    for k, v in options.items():
        o = spec.get(k)
        if o is None:
            raise Error(kind="invalid_argument")
        t = o["type"]
        if v is None:  # not given (C-OPT-2)
            continue
        if t.startswith("enum<") and v not in t[5:-1].split(","):
            raise Error(kind="invalid_argument")
        if t == "bool" and not isinstance(v, bool):
            raise Error(kind="invalid_argument")
    return {k: o["default"] if options.get(k) is None else options[k] for k, o in spec.items()}


def require_valid(c: Obj, value: object, mode: str = "permissive") -> str:
    """Return the canonical form of a valid value (C-SIG-6).

    Shape faults (normalisation, all-same, constraints) raise invalid_input; a wrong
    check digit raises invalid_check_digit.
    """
    s = normalise(c["normalisation"], value)
    if c["normalisation"].get("rejectAllSame") and len(set(s)) == 1:
        raise Error(kind="invalid_input")
    for k in c.get("constraints", []):
        if "".join(s[p - 1] for p in k["positions"]) not in k["in"]:
            raise Error(kind="invalid_input")
    if not all(s[d["target"] - 1] in accepted(d, s, mode) for d in descriptors(c)):
        raise Error(kind="invalid_check_digit")
    return s


def is_valid(c: Obj, value: object, mode: str = "permissive") -> bool:
    """Return whether `value` is valid under the contract. Never raises Error."""
    try:
        require_valid(c, value, mode)
    except Error:
        return False
    return True


def pick_mask(n: Obj, s: str, name: str = "default") -> str:
    """Return the mask for canonical `s`: a string, named masks, or a class selector (DEC-114)."""
    m = n.get("mask")
    if isinstance(m, dict) and "position" in m:
        sel = cast("dict[str, Any]", m)
        p = int(sel["position"])
        if not 1 <= p <= len(s):
            msg = f"mask position {p} is outside the canonical length {len(s)}"
            raise ValueError(msg)
        m = sel["digit"] if "0" <= s[p - 1] <= "9" else sel["letter"]
    elif isinstance(m, dict):
        m = cast("dict[str, str]", m).get(name)
    if not m:
        msg = f"no mask {name!r}"
        raise NotInContractError(msg)
    return cast("str", m)


def apply_mask(mask: str, s: str) -> str:
    """Fill a mask: `d` prints the next canonical char, `*` consumes it and prints `*`, others are literal."""
    it = iter(s)
    return "".join(next(it) if ch == "d" else (next(it) and "*") if ch == "*" else ch for ch in mask)


def generate(c: Obj, opts: Obj) -> str:
    """Draw random values until one is valid under strict rules; format it when `opts["formatted"]` is set."""
    n = c["normalisation"]
    length = max(n["length"])
    alpha = alphabet(n["alphabet"])
    ds = descriptors(c)
    if not ds:
        msg = "no executable descriptors"
        raise NotInContractError(msg)
    while True:
        s = [random.choice(alpha) for _ in range(length)]
        for span, kind in n.get("positionAlphabet", {}).items():
            a, _, b = span.partition("-")
            for i in range(int(a) - 1, int(b or a)):
                s[i] = random.choice(alphabet(kind))
        for d in ds:
            s[d["target"] - 1] = "0"
        for d in ds:
            s[d["target"] - 1] = accepted(d, "".join(s), None)[0]
        out = "".join(s)
        if is_valid(c, out, "strict"):
            break
    return apply_mask(pick_mask(n, out), out) if opts.get("formatted") else out


def check_prefixes(c: Obj, s: str) -> None:
    """C-SIG-2: format and parse check the constraints marked parseAndFormat (fixed prefixes), not the check digits."""
    for k in c.get("constraints", []):
        if k.get("parseAndFormat") and "".join(s[p - 1] for p in k["positions"]) not in k["in"]:
            raise Error(kind="invalid_input")


def parse_value(c: Obj, value: object) -> str:
    """Return the canonical form of a value that parse accepts (the shape and the prefixes, C-SIG-2)."""
    s = normalise(c["normalisation"], value)
    check_prefixes(c, s)
    return s


def format_value(c: Obj, fn: Obj, opts: Obj, value: object) -> str:
    """Format a value with the mask named by the option that is set, else the default mask."""
    s = normalise(c["normalisation"], value)
    check_prefixes(c, s)
    mask = c["normalisation"].get("mask")
    if isinstance(mask, dict) and "position" in mask and any(o.get("mask") for o in fn.get("options", [])):
        msg = "a position-class mask cannot combine with named option masks (DEC-114)"
        raise ValueError(msg)
    chosen = [o["mask"] for o in fn.get("options", []) if o.get("mask") and opts.get(o["name"])]
    return apply_mask(pick_mask(c["normalisation"], s, chosen[0] if chosen else "default"), s)


def lookup(c: Obj, lk: Obj, value: object) -> Obj:
    """Return the table row of a valid value's key, with the key too when the lookup names a `keyField`."""
    s = require_valid(c, value)
    key = "".join(s[p - 1] for p in lk["key"])
    row = {lk["field"]: c["data"][lk["table"]]["values"][key]}
    return {lk["keyField"]: key, **row} if "keyField" in lk else row


def from_reference(fn_id: str, args: Sequence[object], options: Obj) -> object:
    """Run a call through the reference evaluator, which has no answer for some functions."""
    if fn_id.endswith(".generate"):  # the reference evaluator has no generate rows (ie.generate): a gap
        msg = f"{fn_id}: the reference evaluator has no row for generate"
        raise NotInContractError(msg)
    got = reference.answer(fn_id, list(args), options)
    if got is None:
        msg = f"{fn_id}: the evaluator has no answer for it"
        raise NotInContractError(msg)
    if "error" in got:
        raise Error(kind=got["error"]["kind"])
    return got["returns"]


def call(fn_id: str, args: Sequence[object], options: Obj | None = None) -> object:
    """Run a contract function, such as `cpf.isValid`, on JSON args and options."""
    domain, op = fn_id.split(".")
    if domain in reference.DOMAINS:
        return from_reference(fn_id, args, options or {})
    c = load(domain)
    fn = c["functions"][op]
    opts = check_options(fn, options or {})
    kind = fn["kind"]
    if kind == "predicate":
        if not descriptors(c):
            msg = "predicate has no check-digit descriptor: its rules are prose only"
            raise NotInContractError(msg)
        return is_valid(c, args[0], opts.get("mode", "permissive"))
    if "unsupported" in fn["errors"] and kind == "format":
        raise Error(kind="unsupported")
    if kind == "parse":
        return parse_value(c, args[0])
    if kind == "format":
        return format_value(c, fn, opts, args[0])
    if kind == "generate":
        return generate(c, opts)
    if "lookup" in fn:
        return lookup(c, fn["lookup"], args[0])
    msg = f"kind {kind} has no machine form in the contract"
    raise NotInContractError(msg)
