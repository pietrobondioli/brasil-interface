#!/usr/bin/env python3
"""Reference evaluator for weighted-sum rule descriptors (spec/interface/contract-format.md §3, §4.1).

It proves the descriptor format is complete and unambiguous. For every contract in
spec/interface/examples/ and spec/domains/*/contract.json it lints each weighted-sum
descriptor (every reachable value mapped, no default map, strict inside permissive,
weights aligned with inputs), checks that a domain contract lists exactly the catalog's
written functions, and runs the `isValid`, masked `format` and `lookup` cases of contracts whose check
digits are all weighted-sum descriptors. It is not the oracle (that is
the Lean model) and no library may import it. Stdlib only.

Usage: python3 -I spec/tools/descriptor.py
"""
import json
import sys
from pathlib import Path

SPEC = Path(__file__).resolve().parents[1]
DIGITS = "0123456789"
ALPHABETS = {"digits": DIGITS, "alnum-upper": DIGITS + "ABCDEFGHIJKLMNOPQRSTUVWXYZ"}
# C-NORM-2: Unicode White_Space, exactly.
WHITE = "".join(map(chr, [*range(0x09, 0x0E), 0x20, 0x85, 0xA0, 0x1680, *range(0x2000, 0x200B),
                          0x2028, 0x2029, 0x202F, 0x205F, 0x3000]))
VALUE = {"remainder": lambda s, m: s % m, "complement": lambda s, m: m - s % m,
         "times10-remainder": lambda s, m: (s * 10) % m}
REACHABLE = {"remainder": lambda m: range(m), "complement": lambda m: range(1, m + 1),
             "times10-remainder": lambda m: range(m)}


def alphabet(a):
    return set(ALPHABETS[a] if isinstance(a, str) else a)


def position_alphabet(norm, pos):
    """Allowed chars at a 1-based position: the narrowest positionAlphabet span, else the domain alphabet."""
    for span, a in norm.get("positionAlphabet", {}).items():
        lo, _, hi = span.partition("-")
        if int(lo) <= pos <= int(hi or lo):
            return alphabet(a)
    return alphabet(norm["alphabet"])


def entry_sets(entry):
    """(strict set, permissive set) of one map entry. A list is accepted in both modes."""
    if isinstance(entry, str):
        return {entry}, {entry}
    if isinstance(entry, list):
        return set(entry), set(entry)
    return {entry["strict"]}, set(entry["permissive"])


def lint(rid, d, norm):
    errs = []
    target = position_alphabet(norm, d["target"])
    if len(d["weights"]) != len(d["inputs"]):
        errs.append(f"{rid}: {len(d['weights'])} weights for {len(d['inputs'])} inputs")
    if d["target"] in d["inputs"]:
        errs.append(f"{rid}: target {d['target']} is one of its own inputs")
    if d["charValue"] == "digit":
        for p in d["inputs"]:
            if not position_alphabet(norm, p) <= set(DIGITS):
                errs.append(f"{rid}: charValue digit on position {p}, whose alphabet has non-digits")
    reach = set(REACHABLE[d["value"]](d["modulus"]))
    maps = [d["map"]] + [w["map"] for w in d.get("mapWhen", [])]
    for v in sorted(reach):
        if str(v) not in target and str(v) not in d["map"]:
            errs.append(f"{rid}: reachable value {v} is not one {sorted(target)[0]}..{sorted(target)[-1]} char and has no map entry")
    for m in maps:
        for k, e in m.items():
            if int(k) not in reach:
                errs.append(f"{rid}: map key {k} is not reachable")
            strict, permissive = entry_sets(e)
            if not strict <= permissive:
                errs.append(f"{rid}: map key {k}: strict {sorted(strict)} is not inside permissive {sorted(permissive)}")
            if not permissive <= target:
                errs.append(f"{rid}: map key {k}: {sorted(permissive - target)} not allowed at position {d['target']}")
    return errs


def accepted(d, s, mode):
    """Chars accepted at the target position (§4.1 steps 1-5)."""
    def cv(c):
        return int(c) if d["charValue"] == "digit" else ord(c) - 48
    total = sum(cv(s[p - 1]) * w for p, w in zip(d["inputs"], d["weights"]))
    if d.get("productTransform") == "digit-sum":
        total = sum(sum(map(int, str(cv(s[p - 1]) * w))) for p, w in zip(d["inputs"], d["weights"]))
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


def check(contract, value, mode, full=True):
    """(canonical value, failure) where failure is None, "shape" or "digit". full=False checks shape only (C-SIG-2)."""
    if not isinstance(value, str) or len(value) > 256:  # C-NORM-1, C-NORM-8
        return None, "shape"
    norm = contract["normalisation"]
    s = value.strip(WHITE)
    for sep in norm["separators"]:
        s = s.replace(sep, "")
    if norm.get("case") == "upper":  # C-NORM-5: ASCII a-z only
        s = "".join(chr(ord(c) - 32) if "a" <= c <= "z" else c for c in s)
    pad = norm.get("padding")
    if pad and len(s) in pad["from"]:
        s = s.rjust(pad["to"], "0")
    if len(s) not in norm["length"] or any(c not in position_alphabet(norm, i + 1) for i, c in enumerate(s)):
        return None, "shape"
    if not full:
        return s, None
    for c in contract.get("constraints", []):
        if "".join(s[p - 1] for p in c["positions"]) not in c["in"]:
            return s, "shape"
    if norm.get("rejectAllSame") and len(set(s)) == 1:  # C-SIG-6: a shape error, not a check-digit one
        return s, "shape"
    for r in contract["rules"]:
        d = r.get("descriptor")
        if d and d["type"] == "weighted-sum" and s[d["target"] - 1] not in accepted(d, s, mode):
            return s, "digit"
    return s, None


def is_valid(contract, value, mode):
    return check(contract, value, mode)[1] is None


def apply_mask(mask, s):
    """§3: d prints the next canonical char, * hides it, anything else is literal."""
    out, it = [], iter(s)
    for m in mask:
        out.append(next(it) if m == "d" else "*" if m == "*" and next(it) else m)
    return "".join(out)


def run(c, case):
    """Expected-result form for the cases this script can answer, or None."""
    op = case["fn"].split(".")[1]
    fn = c["functions"][op]
    opts = {o["name"]: o for o in fn.get("options", [])}
    for k, v in case.get("options", {}).items():  # C-OPT-1/2: unknown key or value outside the enum
        t = opts.get(k, {}).get("type", "")
        if not t or (t.startswith("enum<") and v not in t[5:-1].split(",")):
            return {"error": {"kind": "invalid_argument"}}
    if op == "isValid":
        return {"returns": is_valid(c, case["args"][0], case.get("options", {}).get("mode", "permissive"))}
    if fn["kind"] == "format" and c["normalisation"].get("mask"):
        s, bad = check(c, case["args"][0], "permissive", full=False)
        if bad:
            return {"error": {"kind": "invalid_input"}}
        masks = c["normalisation"]["mask"]
        name = next((o["mask"] for k, o in opts.items() if o.get("mask") and case.get("options", {}).get(k)), "default")
        return {"returns": apply_mask(masks if isinstance(masks, str) else masks[name], s)}
    if "lookup" in fn:
        s, bad = check(c, case["args"][0], "permissive")
        if bad:
            return {"error": {"kind": "invalid_input" if bad == "shape" else "invalid_check_digit"}}
        lk = fn["lookup"]
        key = "".join(s[p - 1] for p in lk["key"])
        out = {lk["keyField"]: key} if lk.get("keyField") else {}
        out[lk["field"]] = c["data"][lk["table"]]["values"][key]
        return {"returns": out}
    return None


def data_errors(c, path):
    """Packages, row tables, table lookups and network fixtures must point at things that exist."""
    errs, tables = [], {}
    for t, d in c.get("data", {}).items():
        if "package" in d:
            pkg = SPEC / "data" / (d["package"].split(".", 1)[1] + ".json")
            if not pkg.is_file():
                errs.append(f"data {t}: package file {pkg.relative_to(SPEC)} does not exist")
                continue
            d = json.loads(pkg.read_text())
        if "columns" in d:
            tables[t] = d["columns"]
            errs += [f"data {t}: row {i} has {len(r)} cells, not {len(d['columns'])}" for i, r in enumerate(d["rows"]) if len(r) != len(d["columns"])]
        else:
            tables[t] = None
    for op, fn in c["functions"].items():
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
    kinds = {f"{c['domain']}.{op}": fn["kind"] for op, fn in c["functions"].items()}
    for k in c["cases"]:
        fx = k.get("fixture")
        if fx and not (path.parent / "fixtures" / f"{fx}.json").is_file():
            errs.append(f"{k['id']}: fixture {fx} does not exist")
        if kinds.get(k["fn"]) == "network" and "fixture" not in k and "error" not in k["expect"]:
            errs.append(f"{k['id']}: a network case that returns needs a fixture")
    return errs


def main():
    errs, ran = [], 0
    files = sorted(SPEC.glob("interface/examples/*.json")) + sorted(SPEC.glob("domains/*/contract.json"))
    catalog = json.loads((SPEC / "catalog/catalog.json").read_text())["functions"]
    for f in files:
        c = json.loads(f.read_text())
        name = f.relative_to(SPEC)
        ids = {r["id"] for r in c["rules"]}
        if f.name == "contract.json":
            written = {x["op"] for x in catalog if x["domain"] == c["domain"] and x["doc"] == "written" and x["status"] == "ship"}
            if set(c["functions"]) != written:
                errs.append(f"{name}: functions {sorted(c['functions'])} differ from the catalog's written functions {sorted(written)}")
        case_ids = [k["id"] for k in c["cases"]]
        errs += [f"{name}: duplicate case id {i}" for i in sorted({i for i in case_ids if case_ids.count(i) > 1})]
        fns = {f"{c['domain']}.{op}" for op in c["functions"]}
        errs += [f"{name}: {k['id']} calls {k['fn']}, not a function of this contract" for k in c["cases"] if k["fn"] not in fns]
        errs += [f"{name}: {e}" for e in data_errors(c, f)]
        for op, fn in c["functions"].items():  # a constraint and a lookup table on the same positions must agree
            lk = fn.get("lookup")
            for k in c.get("constraints", []):
                if lk and k["positions"] == lk["key"] and set(k["in"]) != set(c["data"][lk["table"]]["values"]):
                    errs.append(f"{name}: constraint {k['rule']} and table {lk['table']} list different keys")
        kinds = {r["descriptor"]["type"] for r in c["rules"] if r.get("descriptor")}
        runnable = kinds <= {"weighted-sum"}
        for r in c["rules"]:
            d = r.get("descriptor")
            if d and d["type"] == "weighted-sum":
                errs += [f"{name}: {e}" for e in lint(r["id"], d, c["normalisation"])]
        for case in c["cases"]:
            errs += [f"{name}: {case['id']} cites unknown rule {x}" for x in case["rules"] if x not in ids]
            if not runnable or not isinstance(case["expect"], dict) or set(case["expect"]) - {"returns", "error"}:
                continue
            got = run(c, case)
            if got is None:
                continue
            ran += 1
            if got != case["expect"]:
                errs.append(f"{name}: {case['id']} {case['args'][:1]!r} expected {case['expect']} got {got}")
    for e in errs:
        print(f"error: {e}", file=sys.stderr)
    print(f"{len(files)} contracts, {ran} cases, {len(errs)} errors")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
