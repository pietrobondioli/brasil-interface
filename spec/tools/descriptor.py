"""Reference evaluator for contracts (spec/interface/contract-format.md).

It proves the contract format is complete and unambiguous. For every contract in
spec/interface/examples/ and spec/domains/*/contract.json it lints each weighted-sum
descriptor, also inside `select` (every reachable value mapped, no default map, strict inside
permissive, weights aligned with inputs), checks that a domain contract lists exactly the
catalog's written functions, and answers the cases it can:

- from the contract alone: `isValid`, masked `format`, `parse`, `lookup` (table or `tableLookup`),
  with argument-keyed normalisation and `select`/`reject` descriptors;
- through spec/tools/reference/ where a rule is not data: currency words, the holiday table
  (Easter), the Pix BR Code, boleto fields and due date, and the BCB SGS and IBGE clients, which run
  against the recorded fixtures (no network).

It is not the oracle (that is the Lean model) and no library may import it. Stdlib only.

Usage: python3 -I spec/tools/descriptor.py [-v]   (-v lists the cases it cannot answer)
"""

import json
import sys
from collections import Counter
from collections.abc import Callable, Collection, Iterator
from pathlib import Path
from typing import Any, TypeIs

sys.path.insert(0, str(Path(__file__).resolve().parent / "reference"))  # -I leaves the script dir out

import bcbsgs
import boleto
import brasilapi
import cep
import currency
import date
import focus
import ibge
import network
import phone
import pixcode
import ptax
from norm import CAP, CASE_OFFSET, WHITE, RefError, collapse, fold, trim
from norm import uf as norm_uf

SPEC = Path(__file__).resolve().parents[1]
REPLAY_CASES = SPEC.parent / "tools/replay/cases"
DIGITS = "0123456789"
ALPHABETS = {"digits": DIGITS, "alnum-upper": DIGITS + "ABCDEFGHIJKLMNOPQRSTUVWXYZ"}
ASCII_ZERO = 48  # an alnum charValue is its code minus 48: '0' = 0, 'A' = 17


def remainder(s: int, m: int) -> int:
    """Return s mod m: the `remainder` value of §4.1."""
    return s % m


def complement(s: int, m: int) -> int:
    """Return m - (s mod m): the `complement` value of §4.1."""
    return m - s % m


def times10_remainder(s: int, m: int) -> int:
    """Return (s * 10) mod m: the `times10-remainder` value of §4.1."""
    return (s * 10) % m


VALUE: dict[str, Callable[[int, int], int]] = {
    "remainder": remainder,
    "complement": complement,
    "times10-remainder": times10_remainder,
}
REACHABLE: dict[str, Callable[[int], range]] = {
    "remainder": range,
    "complement": lambda m: range(1, m + 1),
    "times10-remainder": range,
}


def alphabet(a: str | list[str]) -> set[str]:
    """Return the chars of a named alphabet, or of an explicit list."""
    return set(ALPHABETS[a] if isinstance(a, str) else a)


def position_alphabet(norm: dict[str, Any], pos: int) -> set[str]:
    """Return the allowed chars at a 1-based position: the narrowest positionAlphabet span, else the domain alphabet."""
    for span, a in norm.get("positionAlphabet", {}).items():
        lo, _, hi = span.partition("-")
        if int(lo) <= pos <= int(hi or lo):
            return alphabet(a)
    return alphabet(norm["alphabet"])


def is_row(v: object) -> TypeIs[dict[str, Any]]:
    """Return True for a JSON object, so its keys read as str."""
    return isinstance(v, dict)


def entry_sets(entry: str | list[str] | dict[str, Any]) -> tuple[set[str], set[str]]:
    """Return (strict set, permissive set) of one map entry. A list is accepted in both modes."""
    if isinstance(entry, str):
        return {entry}, {entry}
    if isinstance(entry, list):
        return set(entry), set(entry)
    return {entry["strict"]}, set(entry["permissive"])


def map_errors(rid: str, d: dict[str, Any], m: dict[str, Any], target: set[str], reach: set[int]) -> list[str]:
    """Return the errors of one map: keys reachable, strict inside permissive, chars allowed at the target."""
    errs: list[str] = []
    for k, e in m.items():
        if int(k) not in reach:
            errs.append(f"{rid}: map key {k} is not reachable")
        strict, permissive = entry_sets(e)
        if not strict <= permissive:
            errs.append(f"{rid}: map key {k}: strict {sorted(strict)} is not inside permissive {sorted(permissive)}")
        if not permissive <= target:
            errs.append(f"{rid}: map key {k}: {sorted(permissive - target)} not allowed at position {d['target']}")
    return errs


def lint(
    rid: str, d: dict[str, Any], norm: dict[str, Any], refused: Collection[tuple[int, str]] = frozenset()
) -> list[str]:
    """Return the lint errors of one descriptor.

    refused: (position, char) pairs a reject removes for the length this descriptor runs on.
    """
    errs: list[str] = []
    target = position_alphabet(norm, d["target"])
    if len(d["weights"]) != len(d["inputs"]):
        errs.append(f"{rid}: {len(d['weights'])} weights for {len(d['inputs'])} inputs")
    if d["target"] in d["inputs"]:
        errs.append(f"{rid}: target {d['target']} is one of its own inputs")
    if d["charValue"] == "digit":
        errs += [
            f"{rid}: charValue digit on position {p}, whose alphabet has non-digits"
            for p in d["inputs"]
            if not {c for c in position_alphabet(norm, p) if (p, c) not in refused} <= set(DIGITS)
        ]
    reach = set(REACHABLE[d["value"]](d["modulus"]))
    errs += [
        f"{rid}: reachable value {v} is not one {min(target)}..{max(target)} char and has no map entry"
        for v in sorted(reach)
        if str(v) not in target and str(v) not in d["map"]
    ]
    for m in [d["map"], *(w["map"] for w in d.get("mapWhen", []))]:
        errs += map_errors(rid, d, m, target, reach)
    return errs


def accepted(d: dict[str, Any], s: str, mode: str) -> set[str]:
    """Return the chars accepted at the target position (§4.1 steps 1-5)."""

    def cv(c: str) -> int:
        """Return the numeric value of one char of the sum."""
        return int(c) if d["charValue"] == "digit" else ord(c) - ASCII_ZERO

    total = sum(cv(s[p - 1]) * w for p, w in zip(d["inputs"], d["weights"], strict=True))
    if d.get("productTransform") == "digit-sum":
        total = sum(sum(map(int, str(cv(s[p - 1]) * w))) for p, w in zip(d["inputs"], d["weights"], strict=True))
    v = str(VALUE[d["value"]](total, d["modulus"]))
    table = d["map"]
    for w in d.get("mapWhen", []):  # first matching condition wins
        if "".join(s[p - 1] for p in w["if"]["positions"]) in w["if"]["in"] and v in w["map"]:
            table = w["map"]
            break
    if v not in table:
        return {v}  # lint guarantees v is one allowed char
    strict, permissive = entry_sets(table[v])
    return strict if mode == "strict" else permissive


def resolve(norm: dict[str, Any], fn: dict[str, Any], args: list[Any]) -> tuple[dict[str, Any], dict[str, str]]:
    """Return the normalisation for one call, with each field keyed by an argument resolved to its entry.

    A bad UF is invalid_argument (C-NORM-9); a UF with no entry is unsupported.
    """
    out: dict[str, Any] = {}
    chosen: dict[str, str] = {}
    names = [p["name"] for p in fn["params"]]
    for k, v in norm.items():
        if is_row(v) and "argument" in v:
            arg = v["argument"]
            if arg not in chosen:
                chosen[arg] = norm_uf(args[names.index(arg)])
            if chosen[arg] not in v["cases"]:
                raise RefError(kind="unsupported")
            out[k] = v["cases"][chosen[arg]]
        else:
            out[k] = v
    return out, chosen


def scoped(d: dict[str, Any], length: int | None = None) -> Iterator[tuple[dict[str, Any], int | None]]:
    """Yield (descriptor, length it is reached under) for d and every descriptor inside it."""
    yield d, length
    if d["type"] == "select":
        for key, ds in d["cases"].items():
            for x in ds:
                yield from scoped(x, int(key) if d["on"].get("length") else length)


def refusals(rules: list[dict[str, Any]]) -> dict[int | None, set[tuple[int, str]]]:
    """Return {length: {(position, char)}} that a select on one position rejects outright."""
    out: dict[int | None, set[tuple[int, str]]] = {}
    for r in rules:
        for d, length in scoped(r.get("descriptor") or {"type": "none"}):
            if d["type"] == "select" and len(d["on"].get("positions", [])) == 1:
                for key, ds in d["cases"].items():
                    if ds and all(x["type"] == "reject" for x in ds):
                        out.setdefault(length, set()).add((d["on"]["positions"][0], key))
    return out


def evaluate(d: dict[str, Any], s: str, mode: str, chosen: dict[str, str], *, digits: bool = True) -> str | None:
    """Return the outcome of one descriptor: None, "shape" (a reject) or "digit" (a check digit fails).

    digits=False evaluates rejects only, so a check digit never reads a value a reject refuses.
    """
    if d["type"] == "reject":
        return "shape"
    if d["type"] == "weighted-sum":
        return None if not digits or s[d["target"] - 1] in accepted(d, s, mode) else "digit"
    if d["type"] == "select":
        on = d["on"]
        key = (
            str(len(s))
            if on.get("length")
            else chosen[on["argument"]]
            if "argument" in on
            else "".join(s[p - 1] for p in on["positions"])
        )
        found = [evaluate(x, s, mode, chosen, digits=digits) for x in d["cases"].get(key, [])]  # no entry: no rule (§4)
        return "shape" if "shape" in found else "digit" if "digit" in found else None
    raise ValueError(d["type"])


def strip_separators(norm: dict[str, Any], s: str) -> str:
    """Remove the separators anywhere (C-NORM-3), or only where the mask prints them (DEC-292, DEC-297)."""
    if norm.get("separatorsAt") == "mask":
        mask = norm["mask"]
        if len(s) != len(mask) or any(m not in ("d", c) for c, m in zip(s, mask, strict=True)):
            return s
        return "".join(c for c, m in zip(s, mask, strict=True) if m == "d")
    for sep in norm["separators"]:
        s = s.replace(sep, "")
    return s


def canonical(norm: dict[str, Any], value: object) -> str | None:
    """Return the canonical string of a value under the normalisation, or None when its shape is wrong."""
    if not isinstance(value, str) or len(value) > CAP:  # C-NORM-1, C-NORM-8
        return None
    s = strip_separators(norm, value.strip(WHITE))
    mask = norm.get("mask")
    if isinstance(mask, str) and len(s) == len(mask) and all(m in ("d", c) for m, c in zip(mask, s, strict=True)):
        s = "".join(c for m, c in zip(mask, s, strict=True) if m == "d")  # DEC-122: a printed mark counts in its place
    printed = norm.get("printed")  # DEC-122, DEC-244: the printed separator counts only at its printed places
    if printed:
        places = printed["after"] if isinstance(printed["after"], list) else [printed["after"]]
        dots = [i for i, ch in enumerate(s) if ch == printed["separator"]]
        complete = len(s) - len(dots) in norm["length"]  # a complete value carries every printed separator
        if any(i not in places for i in dots) or (complete and dots and dots != places):
            return None
        s = s.replace(printed["separator"], "")
    if norm.get("case") == "upper":  # C-NORM-5: ASCII a-z only
        s = "".join(chr(ord(c) - CASE_OFFSET) if "a" <= c <= "z" else c for c in s)
    pad = norm.get("padding")
    if pad and len(s) in pad["from"]:
        s = s.rjust(pad["to"], "0")
    if len(s) not in norm["length"] or any(c not in position_alphabet(norm, i + 1) for i, c in enumerate(s)):
        return None
    return s


def check(
    contract: dict[str, Any],
    value: object,
    mode: str,
    *,
    full: bool = True,
    call: tuple[dict[str, Any] | None, list[Any]] | None = None,
) -> tuple[str, str | None]:
    """Return (canonical value, failure), where failure is None, "shape" or "digit".

    full=False checks shape only (C-SIG-2): rejects still apply, check digits do not.
    call = (fn, args) resolves argument-keyed normalisation.
    """
    fn, args = call or (None, [])
    norm, chosen = (
        resolve(contract["normalisation"], fn, args) if fn else (contract["normalisation"], {})
    )  # C-SIG-12: before the value
    s = canonical(norm, value)
    if s is None:
        return "", "shape"
    for c in contract.get("constraints", []):
        if (full or c.get("parseAndFormat")) and "".join(s[p - 1] for p in c["positions"]) not in c["in"]:
            return s, "shape"
    if full and norm.get("rejectAllSame") and len(set(s)) == 1:  # C-SIG-6: a shape error, not a check-digit one
        return s, "shape"
    rules = set(fn["rules"]) if fn else None
    ds = [
        r["descriptor"]
        for r in contract["rules"]
        if r.get("descriptor")
        and r["descriptor"]["type"] in ("weighted-sum", "select")
        and (rules is None or r["id"] in rules)
    ]
    if any(evaluate(d, s, mode, chosen, digits=False) for d in ds):
        return s, "shape"
    return s, "digit" if full and any(evaluate(d, s, mode, chosen) for d in ds) else None


def apply_mask(mask: str, s: str) -> str:
    """Return the masked value: d prints the next canonical char, * hides it, anything else is literal (§3)."""
    it = iter(s)
    return "".join(next(it) if m == "d" else "*" if m == "*" and next(it) else m for m in mask)


def pick_mask(masks: str | dict[str, Any], name: str, s: str) -> str:
    """Return the mask: a mask string, a named mask, a mask keyed by canonical length, or a class selector (§3)."""
    if isinstance(masks, str):
        return masks
    if "position" in masks:  # DEC-114: the class of the canonical char at position, digit or letter
        p = masks["position"]
        if not 1 <= p <= len(s):
            msg = f"mask position {p} is outside the canonical length {len(s)}"
            raise ValueError(msg)
        return masks["digit"] if "0" <= s[p - 1] <= "9" else masks["letter"]
    if all(k.isdigit() for k in masks):
        return masks[str(len(s))]
    return masks[name]


CNAE_MASK = "dddd-d/dd"


def cnae_key(v: str) -> str:
    """Return the seven digits of a CNAE value: spaces removed, the printed form NNNN-N/NN read (cnae.R3)."""
    s = trim(v).replace(" ", "")
    return s[:4] + s[5] + s[7:] if len(s) == len(CNAE_MASK) and s[4] == "-" and s[6] == "/" else s


FOLDS: dict[str | None, Callable[[str], str]] = {
    None: lambda v: v,
    "C-NORM-9": norm_uf,
    "C-NORM-10": fold,
    "municipality.R3": lambda v: fold(collapse(v)),
    "cfop.R2": lambda v: trim(v).replace(".", "").replace(" ", ""),
    "cnae.R3": cnae_key,
}


def table_file(d: dict[str, Any]) -> Path:
    """Return the spec/data file a table names."""
    return SPEC / "data" / (d["table"].split(".", 1)[1] + ".json")


def table(c: dict[str, Any], name: str) -> list[dict[str, Any]]:
    """Return the rows of a data table, one dict per row."""
    entry = c["data"][name]
    d = json.loads(table_file(entry).read_text()) if "table" in entry else entry
    return [dict(zip(entry.get("fields", d["columns"]), r, strict=True)) for r in d["rows"]]


def table_lookup(c: dict[str, Any], fn: dict[str, Any], args: list[Any]) -> object:
    """Return the row of a tableLookup, or None.

    Each argument is folded as its match says, then the one row whose folded column equals it is taken.
    A key that fails the contract's normalisation, or matches nothing, gives none (C-NULL-1).
    """
    tl, names = fn["tableLookup"], [p["name"] for p in fn["params"]]
    keys: dict[str, str] = {}
    for m in tl["match"]:
        v = args[names.index(m["param"])]
        if m["fold"] == "C-NORM-9":
            keys[m["column"]] = norm_uf(v)
            continue
        if not isinstance(v, str) or len(v) > CAP or (m["fold"] and not trim(v)):  # C-NORM-1, C-NORM-8
            return None
        if m["fold"] is None:  # the key itself: the domain normalisation decides its shape
            s, bad = check(c, v, "permissive", full=False)
            if bad:
                return None
            keys[m["column"]] = s
        else:
            keys[m["column"]] = FOLDS[m["fold"]](v)
    folds = {m["column"]: FOLDS[m["fold"]] for m in tl["match"]}
    hits = [r for r in table(c, tl["table"]) if all(folds[k](r[k]) == v for k, v in keys.items())]
    if len(hits) > 1:
        msg = f"tableLookup {keys} matches {len(hits)} rows"
        raise ValueError(msg)
    if not hits:
        return None
    return hits[0] if tl["returns"].startswith("record<") else hits[0][tl["returns"]]


def normalised(
    c: dict[str, Any], fn: dict[str, Any], op: str, opts: dict[str, Any], args: list[Any]
) -> dict[str, object] | None:
    """Return isValid, parse or format from the normalisation and the descriptors, or None."""
    argfn = (
        fn
        if any(p["type"] == "uf" for p in fn["params"])
        or any(r.get("descriptor", {}).get("type") == "select" for r in c["rules"])
        else None
    )
    call = (argfn, args)
    if op == "isValid":
        return {"returns": check(c, args[0], opts.get("mode", "permissive"), call=call)[1] is None}
    if fn["kind"] == "parse" and "lengths" not in fn:
        s, bad = check(c, args[0], "permissive", full=False, call=call)
        return {"error": {"kind": "invalid_input"}} if bad else {"returns": s}
    if (
        fn["kind"] == "format"
        and "lengths" not in fn
        and any(k.get("parseAndFormat") for k in c.get("constraints", []))
    ):
        s, bad = check(c, args[0], "permissive", full=False, call=call)
        return {"error": {"kind": "invalid_input"}} if bad else {"returns": s}
    if fn["kind"] == "format" and c["normalisation"].get("mask"):
        s, bad = check(c, args[0], "permissive", full=False, call=call)
        if bad:
            return {"error": {"kind": "invalid_input"}}
        norm = resolve(c["normalisation"], argfn, args)[0] if argfn else c["normalisation"]
        opt = {o["name"]: o for o in fn.get("options", [])}
        name = next((o["mask"] for k, o in opt.items() if o.get("mask") and opts.get(k)), "default")
        if isinstance(norm["mask"], dict) and "position" in norm["mask"] and any(o.get("mask") for o in opt.values()):
            msg = "a position-class mask cannot combine with named option masks (DEC-114)"
            raise ValueError(msg)
        return {"returns": apply_mask(pick_mask(norm["mask"], name, s), s)}
    return None


def lookup(c: dict[str, Any], fn: dict[str, Any], args: list[Any]) -> dict[str, object]:
    """Return the table value for the key that the canonical value's positions give."""
    s, bad = check(c, args[0], "permissive")
    if bad:
        return {"error": {"kind": "invalid_input" if bad == "shape" else "invalid_check_digit"}}
    lk = fn["lookup"]
    key = "".join(s[p - 1] for p in lk["key"])
    out: dict[str, Any] = {lk["keyField"]: key} if lk.get("keyField") else {}
    out[lk["field"]] = c["data"][lk["table"]]["values"][key]
    return {"returns": out}


def generic(
    c: dict[str, Any], case: dict[str, Any], fn: dict[str, Any], op: str, opts: dict[str, Any]
) -> dict[str, object] | None:
    """Return the answer from the contract alone, or None."""
    args = case["args"]
    if "tableLookup" in fn:
        return {"returns": table_lookup(c, fn, args)}
    if fn["kind"] in ("predicate", "format", "parse") and "normalisation" in c and "length" in c["normalisation"]:
        if any(r.get("descriptor") and r["descriptor"]["type"] not in ("weighted-sum", "select") for r in c["rules"]):
            return None
        prose_only = not any(r.get("descriptor") for r in c["rules"])
        # phone and licensePlate parse rules are prose only: shape alone is not the answer.
        if prose_only and (
            fn["kind"] == "predicate" or (fn["kind"] == "parse" and c["domain"] in ("phone", "licensePlate"))
        ):
            return None
        got = normalised(c, fn, op, opts, args)
        if got is not None:
            return got
    if "lookup" in fn:
        return lookup(c, fn, args)
    return None


TYPES: dict[str, type] = {"bool": bool, "int": int, "string": str}
NETWORK: dict[str, Callable[[dict[str, Any], dict[str, Any], network.Http], object]] = {
    "bcbFocus": focus.answer,
    "bcbPtax": ptax.answer,
    "bcbSgs": bcbsgs.answer,
    "brasilApi": brasilapi.answer,
    "cep": cep.answer,
    "ibge": ibge.answer,
}


def bad_option(fn: dict[str, Any], opts: dict[str, Any]) -> bool:
    """Return whether an option is unknown, of the wrong type, or outside its enum (C-OPT-1, C-OPT-2). A null passes."""
    known = {o["name"]: o for o in fn.get("options", [])}
    for k, v in opts.items():
        t = known.get(k, {}).get("type", "")
        if t and v is None:
            continue
        if not t or (t.startswith("enum<") and v not in t[5:-1].split(",")) or (t in TYPES and type(v) is not TYPES[t]):
            return True
    return False


def domain_answer(c: dict[str, Any], case: dict[str, Any]) -> object:
    """Return the reference evaluator's answer for the case's domain, or None."""
    if c["domain"] == "boleto" and "extract" in c["functions"].get("getInfo", {}):

        def status(o: str, v: object, *, full: bool = True) -> tuple[str, str | None]:
            """Return the check of a boleto value under one of its functions' descriptors."""
            return check(c, v, "permissive", full=full, call=(c["functions"][o], [v]))

        return boleto.answer(c, case, status)
    if c["domain"] == "currency":
        return currency.answer(case)
    if c["domain"] == "pixCode":
        return pixcode.answer(case)
    if c["domain"] == "date":
        return date.answer(c, case)
    if c["domain"] == "phone" and case["fn"] == "phone.format":
        return phone.answer(case)
    return None


def run(c: dict[str, Any], case: dict[str, Any], path: Path) -> object:
    """Return the expected-result form for a case, or None when nothing here can answer it."""
    op = case["fn"].split(".")[1]
    fn = c["functions"][op]
    opts: dict[str, Any] = case.get("options") or {}
    if bad_option(fn, opts):
        return {"error": {"kind": "invalid_argument"}}
    opts = {k: v for k, v in opts.items() if v is not None}  # not given (C-OPT-2)
    case = {**case, "options": opts}
    if fn["kind"] == "network":
        return network.run(lambda http: NETWORK[c["domain"]](c, case, http), case, path.parent / "fixtures")
    try:
        got = generic(c, case, fn, op, opts)
    except RefError as e:
        return {"error": {"kind": e.kind}}
    return got if got is not None else domain_answer(c, case)


def data_tables(c: dict[str, Any]) -> tuple[list[str], dict[str, Any]]:
    """Return the errors of the data tables and each table's columns (None for a table without columns).

    Every data table's file must exist and every row must have one cell per column.
    """
    errs: list[str] = []
    tables: dict[str, Any] = {}
    for t, spec in c.get("data", {}).items():
        d = spec
        if "table" in spec:
            file = table_file(spec)
            if not file.is_file():
                errs.append(f"data {t}: table file {file.relative_to(SPEC)} does not exist")
                continue
            d = json.loads(file.read_text())
        if "columns" in d:
            tables[t] = spec.get("fields", d["columns"])
            errs += [
                f"data {t}: row {i} has {len(r)} cells, not {len(d['columns'])}"
                for i, r in enumerate(d["rows"])
                if len(r) != len(d["columns"])
            ]
        else:
            tables[t] = None
    return errs, tables


def function_errors(op: str, fn: dict[str, Any], tables: dict[str, Any]) -> list[str]:
    """Return the errors of one function's table lookup, network, lookup and option declarations."""
    errs: list[str] = []
    tl = fn.get("tableLookup")
    if tl:
        params = {p["name"] for p in fn["params"]}
        if tl["table"] not in tables:
            errs.append(f"{op}: tableLookup table {tl['table']} is not in data")
        for m in tl["match"]:
            if m["param"] not in params:
                errs.append(f"{op}: tableLookup param {m['param']} is not a parameter")
            if tables.get(tl["table"]) and m["column"] not in tables[tl["table"]]:
                errs.append(f"{op}: tableLookup column {m['column']} is not in {tl['table']}")
    if (fn["kind"] == "network") != ("request" in fn):
        errs.append(f"{op}: a network function needs `request`, and only a network function has one")
    if fn["kind"] == "lookup" and set(fn["errors"]) - {"invalid_argument", "unsupported"}:
        errs.append(
            f"{op}: a lookup never raises for its key, "
            "so errors may hold only invalid_argument and unsupported (C-NULL-1)"
        )
    if fn.get("options") and "invalid_argument" not in fn["errors"]:
        errs.append(f"{op}: has options, so errors must list invalid_argument (C-OPT-1, C-OPT-2)")
    return errs


def case_errors(c: dict[str, Any], path: Path, kinds: dict[str, str]) -> list[str]:
    """Return the errors of each case's expected error kind and fixture."""
    errs: list[str] = []
    for k in c["cases"]:
        fn = c["functions"].get(k["fn"].split(".")[1], {})
        kind = k["expect"].get("error", {}).get("kind")
        undeclared = (
            kind == "invalid_argument" and k.get("options") and not fn.get("options")
        )  # the JSON boundary refuses it
        if kind and kind not in fn.get("errors", [kind]) and not undeclared:
            errs.append(f"{k['id']}: expects {kind}, which {k['fn']} does not list in errors")
        fx = k.get("fixture")
        if fx and not (path.parent / "fixtures" / f"{fx}.json").is_file():
            errs.append(f"{k['id']}: fixture {fx} does not exist")
        if kinds.get(k["fn"]) == "network" and "fixture" not in k and "error" not in k["expect"]:
            errs.append(f"{k['id']}: a network case that returns needs a fixture")
    return errs


def data_errors(c: dict[str, Any], path: Path) -> list[str]:
    """Return the errors of a contract's tables, table lookups, network functions and cases."""
    errs, tables = data_tables(c)
    for op, fn in c["functions"].items():
        errs += function_errors(op, fn, tables)
    kinds = {f"{c['domain']}.{op}": fn["kind"] for op, fn in c["functions"].items()}
    return errs + case_errors(c, path, kinds)


def constraint_errors(name: str, c: dict[str, Any]) -> list[str]:
    """Return the errors of constraints that list other keys than a lookup table on the same positions."""
    errs: list[str] = []
    for fn in c["functions"].values():
        lk = fn.get("lookup")
        errs += [
            f"{name}: constraint {k['rule']} and table {lk['table']} list different keys"
            for k in c.get("constraints", [])
            if lk and k["positions"] == lk["key"] and set(k["in"]) != set(c["data"][lk["table"]]["values"])
        ]
    return errs


def norm_variants(norm: dict[str, Any]) -> list[dict[str, Any]]:
    """Return the normalisation once per argument value it is keyed by (all keyed fields share one argument)."""
    keyed = {k: v for k, v in norm.items() if is_row(v) and "argument" in v}
    if not keyed:
        return [norm]
    values = sorted({x for v in keyed.values() for x in v["cases"]})
    return [
        {k: (v["cases"][x] if k in keyed else v) for k, v in norm.items()}
        for x in values
        if all(x in v["cases"] for v in keyed.values())
    ]


def descriptor_errors(name: str, c: dict[str, Any], errs: list[str]) -> None:
    """Append the lint errors of every weighted-sum descriptor, select cases included, under each normalisation."""
    reject_map = refusals(c["rules"])
    for r in c["rules"]:
        if not r.get("descriptor"):
            continue
        for norm in norm_variants(c.get("normalisation", {})):
            for d, length in scoped(r["descriptor"]):
                if d["type"] == "weighted-sum":
                    refused = reject_map.get(length, set()) | reject_map.get(None, set())
                    errs += [f"{name}: {e}" for e in lint(r["id"], d, norm, refused) if f"{name}: {e}" not in errs]


def catalog_errors(name: str, c: dict[str, Any], catalog: list[dict[str, Any]]) -> list[str]:
    """Return the error when a domain contract's functions differ from the catalog's written ones."""
    written = {
        x["op"] for x in catalog if x["domain"] == c["domain"] and x["doc"] == "written" and x["status"] == "ship"
    }
    if set(c["functions"]) != written:
        return [
            f"{name}: functions {sorted(c['functions'])} differ from the catalog's written functions {sorted(written)}"
        ]
    return []


def cite_errors(name: str, cases: list[dict[str, Any]], ids: set[str]) -> list[str]:
    """Return the errors of rule ids that a case cites and the contract does not have."""
    return [
        f"{name}: {case['id']} cites unknown rule {x}" for case in cases for x in case.get("rules", []) if x not in ids
    ]


def expected_rule_errors(name: str, domain: str, cases: list[dict[str, Any]]) -> list[str]:
    """Return the errors of a case that expects an error of its domain's rule and does not cite that rule."""
    errs: list[str] = []
    for case in cases:
        expect: dict[str, Any] = case.get("expect", {})
        error: dict[str, Any] = expect.get("error") or {}
        rule: str = error.get("rule", "")
        if rule.startswith(f"{domain}.R") and rule not in case.get("rules", []):
            errs.append(f"{name}: {case['id']} expects {rule} but its rules do not cite it")
    return errs


def replay_errors() -> list[str]:
    """Return the errors of replay cases that cite no rule, or a rule their domain's contract lacks."""
    errs: list[str] = []
    for f in sorted(REPLAY_CASES.glob("*.json")):
        doc = json.loads(f.read_text())
        name = f.relative_to(SPEC.parent).as_posix()
        contract = json.loads((SPEC / "domains" / doc["domain"] / "contract.json").read_text())
        ids = {r["id"] for r in contract["rules"]}
        errs += [f"{name}: {case['id']} cites no rule" for case in doc["cases"] if not case.get("rules")]
        errs += cite_errors(name, doc["cases"], ids)
    return errs


def answer_of(c: dict[str, Any], case: dict[str, Any], path: Path) -> object:
    """Return what this check answers for a case, or None when it cannot."""
    expect = case["expect"]
    if not is_row(expect) or set(expect) - {"returns", "error"}:
        return None  # property and matches cases belong to the oracle (§7)
    return run(c, case, path)


def type_name_errors(files: list[Path], catalog: list[dict[str, Any]]) -> list[str]:
    """Return the C-NAME-7 errors: a record type named like a class or another record of its package.

    Compared without case, because PHP class names ignore it.
    """
    classes = {(f["package"], f["domain"].lower()): f"the class of domain {f['domain']}" for f in catalog}
    package = {f["id"]: f["package"] for f in catalog}
    errs: list[str] = []
    for f in files:
        c = json.loads(f.read_text())
        if f.name != "contract.json":
            continue
        for p in sorted({package[f"{c['domain']}.{op}"] for op in c["functions"] if f"{c['domain']}.{op}" in package}):
            for t in c.get("types", {}):
                other = classes.setdefault((p, t.lower()), f"a record of domain {c['domain']}")
                if other != f"a record of domain {c['domain']}":
                    errs.append(f"{f.relative_to(SPEC)}: type {t} has the name of {other} in package {p} (C-NAME-7)")
    return errs


def kind_only(expect: dict[str, Any]) -> dict[str, Any]:
    """Drop an error's `rule`: this answerer names none, and the conformance harness checks it (DEC-202)."""
    if "error" not in expect:
        return expect
    return {**expect, "error": {"kind": expect["error"]["kind"]}}


def main() -> None:
    """Check every contract and replay case, print the errors and counts, and exit 1 on any error."""
    errs: list[str] = []
    ran = 0
    skipped: list[str] = []
    total: Counter[str] = Counter()
    answered: Counter[str] = Counter()
    files = sorted(SPEC.glob("interface/examples/*.json")) + sorted(SPEC.glob("domains/*/contract.json"))
    catalog = [f for p in sorted(SPEC.glob("catalog/functions/*.json")) for f in json.loads(p.read_text())]
    for f in files:
        c = json.loads(f.read_text())
        name = f.relative_to(SPEC).as_posix()
        ids = {r["id"] for r in c["rules"]}
        if f.name == "contract.json":
            errs += catalog_errors(name, c, catalog)
        case_ids = [k["id"] for k in c["cases"]]
        errs += [f"{name}: duplicate case id {i}" for i in sorted({i for i in case_ids if case_ids.count(i) > 1})]
        fns = {f"{c['domain']}.{op}" for op in c["functions"]}
        errs += [
            f"{name}: {k['id']} calls {k['fn']}, not a function of this contract"
            for k in c["cases"]
            if k["fn"] not in fns
        ]
        errs += [f"{name}: {e}" for e in data_errors(c, f)]
        errs += constraint_errors(name, c)
        descriptor_errors(name, c, errs)
        errs += cite_errors(name, c["cases"], ids)
        if f.name == "contract.json":
            errs += expected_rule_errors(name, c["domain"], c["cases"])
        for case in c["cases"]:
            total[c["domain"]] += 1
            got = answer_of(c, case, f)
            if got is None:
                skipped.append(case["id"])
                continue
            ran += 1
            answered[c["domain"]] += 1
            if got != kind_only(case["expect"]):
                errs.append(f"{name}: {case['id']} {repr(case['args'])[:80]} expected {case['expect']} got {got}")
    errs += replay_errors()
    errs += type_name_errors(files, catalog)
    errs += date.self_check() + pixcode.self_check()
    for e in errs:
        sys.stderr.write(f"error: {e}\n")
    if "-v" in sys.argv[1:]:
        for d in sorted(total):
            sys.stdout.write(f"{d}: {answered[d]} of {total[d]} cases answered\n")
        sys.stdout.write(f"not answered here: {' '.join(skipped)}\n")
    sys.stdout.write(f"{len(files)} contracts, {ran} of {sum(total.values())} cases answered, {len(errs)} errors\n")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
