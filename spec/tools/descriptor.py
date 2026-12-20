#!/usr/bin/env python3
"""Reference evaluator for check-digit rule descriptors (spec/interface/contract-format.md §4).

It exists to prove the descriptor format is complete and unambiguous: it checks that every
descriptor maps every reachable value (no default map), then runs the cases in
spec/interface/examples/*.json. It is not the oracle (that is the Lean model) and no
library may import it. Stdlib only.

Usage: python3 -I spec/tools/descriptor.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = ROOT / "spec/interface/examples"
DIGITS = set("0123456789")


def reachable(d):
    """Values the `value` step can produce before the map, for the descriptor's modulus."""
    m = d["modulus"]
    if d["value"] == "remainder" or d["value"] == "times10-remainder":
        return set(range(m))
    if d["value"] == "complement":
        return set(range(1, m + 1))
    if d["value"] == "complement-mod":
        return set(range(m))
    raise ValueError(f"unknown value step {d['value']}")


def map_errors(d, alphabet=DIGITS):
    """Every reachable value whose decimal string is not a single allowed char must be mapped."""
    errs = []
    mapped = set(d.get("map", {})) | {k for c in d.get("mapWhen", []) for k in c["map"]}
    for v in sorted(reachable(d)):
        if (str(v) not in alphabet) and str(v) not in d.get("map", {}):
            errs.append(f"{d['id']}: reachable value {v} has no map entry (no default map)")
    for k in mapped:
        if int(k) not in reachable(d):
            errs.append(f"{d['id']}: map key {k} is not reachable")
    return errs


def char_value(c, how):
    if how == "digit":
        if c not in DIGITS:
            raise ValueError(f"non-digit {c!r}")
        return int(c)
    if how == "ascii-minus-48":
        return ord(c) - 48
    raise ValueError(how)


def weights(d, n):
    w = d["weights"]
    if isinstance(w, list):
        if len(w) != n:
            raise ValueError(f"{d['id']}: {len(w)} weights for {n} inputs")
        return w
    cyc, out = w["cycle"], []
    for i in range(n):
        out.append(cyc[i % len(cyc)])
    return out[::-1] if w["from"] == "right" else out


def digit_sum(x):
    return sum(int(c) for c in str(x))


def compute(d, value, mode):
    """Return the set of accepted chars for the target position."""
    xs = [char_value(value[p - 1], d["charValue"]) for p in d["inputs"]]
    ws = weights(d, len(xs))
    prods = [x * w for x, w in zip(xs, ws)]
    if d.get("productTransform") == "digit-sum":
        prods = [digit_sum(p) for p in prods]
    s = sum(prods)
    m = d["modulus"]
    v = {"remainder": s % m, "complement": m - s % m, "times10-remainder": (s * 10) % m,
         "complement-mod": (m - s % m) % m}[d["value"]]
    table = dict(d.get("map", {}))
    for cond in d.get("mapWhen", []):
        seg = "".join(value[p - 1] for p in cond["if"]["positions"])
        if seg in cond["if"]["in"]:
            table.update(cond["map"])
    out = table.get(str(v), str(v))
    if isinstance(out, dict):
        out = out[mode]
    return {out} if isinstance(out, str) else set(out)


def is_valid(contract, value, mode="permissive"):
    n = contract["normalisation"]
    s = value.strip()
    for sep in n["separators"]:
        s = s.replace(sep, "")
    if n.get("case") == "upper":  # C-NORM-5: fold ASCII a-z only
        s = "".join(chr(ord(c) - 32) if "a" <= c <= "z" else c for c in s)
    if len(s) not in n["length"] or any(c not in n["alphabet"] for c in s):
        return False
    for span, kind in n.get("positionAlphabet", {}).items():
        a, _, b = span.partition("-")
        if kind == "digits" and any(c not in DIGITS for c in s[int(a) - 1:int(b or a)]):
            return False
    if n.get("rejectAllSame") and len(set(s)) == 1:
        return False
    for d in contract["descriptors"]:
        if s[d["target"] - 1] not in compute(d, s, mode):
            return False
    return True


def main():
    errs, ran = [], 0
    for f in sorted(EXAMPLES.glob("*.json")):
        c = json.loads(f.read_text())
        for d in c["descriptors"]:
            errs += [f"{f.name}: {e}" for e in map_errors(d)]
        for case in c["cases"]:
            got = is_valid(c, case["args"][0], case.get("options", {}).get("mode", "permissive"))
            ran += 1
            if got != case["expect"]["returns"]:
                errs.append(f"{f.name}: {case['id']} {case['args'][0]!r} expected {case['expect']['returns']} got {got}")
    for e in errs:
        print(f"error: {e}", file=sys.stderr)
    print(f"{ran} cases, {len(errs)} errors")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
