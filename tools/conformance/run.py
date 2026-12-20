"""Shared conformance runner: every case in spec-draft/cases through one language's eval program.

Usage: python3 -E -s -m tools.conformance.run packages/<lang> [--domains cpf,cnpj]
Writes results/<lang>.json: {"functions": {id: pass|fail|missing}, "cases": {...}}.
Exit 1 on any failing case or missing function.
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import NotRequired, TypedDict, cast

from tools.conformance import properties
from tools.conformance.evalproc import JSON, Conformance, EvalProc

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


class Expect(TypedDict, total=False):
    """What a case expects: one of returns, error, matches or property."""

    returns: JSON
    error: dict[str, str]
    matches: str
    property: dict[str, str]


class Case(TypedDict):
    """One case in spec-draft/cases."""

    id: str
    fn: str
    args: list[JSON]
    options: NotRequired[dict[str, JSON]]
    tags: NotRequired[list[str]]
    expect: Expect


class CaseFile(TypedDict):
    """One file in spec-draft/cases: a domain and its cases."""

    domain: str
    cases: list[Case]


def check(ev: EvalProc, case: Case) -> str | None:
    """None when the case passes, else the reason."""
    fn, args, opts, exp = case["fn"], case["args"], case.get("options", {}), case["expect"]
    if "property" in exp:
        return properties.check(ev.call, exp["property"]["name"], fn, args, opts)
    r = ev.call(fn, args, opts)
    if "error" in exp:
        want = {"error": {"kind": exp["error"]["kind"], "function": fn}}
        return None if r == want else f"want {want}, got {r}"
    if "matches" in exp:
        ok = "returns" in r and isinstance(r["returns"], str) and re.fullmatch(exp["matches"], r["returns"])
        return None if ok else f"{r} !~ /{exp['matches']}/"
    want_returns = exp.get("returns")
    return None if r == {"returns": want_returns} else f"want {want_returns!r}, got {r}"


def main() -> None:
    """Run every case of one package and write its results file."""
    ap = argparse.ArgumentParser()
    ap.add_argument("package")
    ap.add_argument("--domains", default="")
    a = ap.parse_args()
    pkg = (ROOT / a.package).resolve()
    conf = cast("Conformance", json.loads((pkg / "conformance.json").read_text()))
    na_tags = set(conf.get("na_tags", []))
    files = sorted((ROOT / "spec-draft/cases").glob("*.json"))
    want = {d for d in a.domains.split(",") if d}
    ev = EvalProc(conf["eval"], cwd=str(pkg))
    status: dict[str, str] = {}
    counts = {"pass": 0, "fail": 0, "n/a": 0}
    for f in files:
        doc = cast("CaseFile", json.loads(f.read_text()))
        if want and doc["domain"] not in want:
            continue
        for case in doc["cases"]:
            fn = case["fn"]
            status.setdefault(fn, "pass")
            if na_tags & set(case.get("tags", [])):
                counts["n/a"] += 1
                continue
            reason = check(ev, case)
            if reason is None:
                counts["pass"] += 1
                continue
            counts["fail"] += 1
            missing = "unknown function" in reason
            status[fn] = "missing" if missing and status[fn] != "fail" else "fail"
            args = json.dumps(case["args"], ensure_ascii=False)
            sys.stdout.write(f"FAIL {case['id']} {args} {case.get('options', {})}: {reason}\n")
    ev.close()
    lang = pkg.name
    out = ROOT / "results" / f"{lang}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(
        json.dumps({"lang": lang, "functions": dict(sorted(status.items())), "cases": counts}, indent=1) + "\n"
    )
    passed = sum(1 for s in status.values() if s == "pass")
    sys.stdout.write(f"{lang}: {passed}/{len(status)} functions pass; cases {counts}\n")
    sys.exit(0 if counts["fail"] == 0 else 1)


if __name__ == "__main__":
    main()
