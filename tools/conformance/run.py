"""Shared conformance runner: every case in spec-draft/cases through one language's eval program.

Usage: python3 -I tools/conformance/run.py packages/<lang> [--domains cpf,cnpj]
Writes results/<lang>.json: {"functions": {id: pass|fail|missing}, "cases": {...}}.
Exit 1 on any failing case or missing function.
"""

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import properties  # noqa: E402
from evalproc import EvalProc  # noqa: E402


def check(ev: EvalProc, case: dict) -> str | None:
    """None when the case passes, else the reason."""
    fn, args, opts, exp = case["fn"], case["args"], case.get("options", {}), case["expect"]
    if "property" in exp:
        return properties.check(ev.call, case, None)
    r = ev.call(fn, args, opts)
    if "error" in exp:
        want = {"error": {"kind": exp["error"]["kind"], "function": fn}}
        return None if r == want else f"want {want}, got {r}"
    if "matches" in exp:
        ok = "returns" in r and isinstance(r["returns"], str) and re.fullmatch(exp["matches"], r["returns"])
        return None if ok else f"{r} !~ /{exp['matches']}/"
    return None if r == {"returns": exp["returns"]} else f"want {exp['returns']!r}, got {r}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("package")
    ap.add_argument("--domains", default="")
    a = ap.parse_args()
    pkg = (ROOT / a.package).resolve()
    conf = json.loads((pkg / "conformance.json").read_text())
    na_tags = set(conf.get("na_tags", []))
    files = sorted((ROOT / "spec-draft/cases").glob("*.json"))
    want = set(filter(None, a.domains.split(",")))
    ev = EvalProc(conf["eval"], cwd=str(pkg))
    status: dict[str, str] = {}
    counts = {"pass": 0, "fail": 0, "n/a": 0}
    for f in files:
        doc = json.loads(f.read_text())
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
            print(f"FAIL {case['id']} {json.dumps(case['args'], ensure_ascii=False)} {case.get('options', {})}: {reason}")
    ev.close()
    lang = pkg.name
    out = ROOT / "results" / f"{lang}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"lang": lang, "functions": dict(sorted(status.items())), "cases": counts}, indent=1) + "\n")
    passed = sum(1 for s in status.values() if s == "pass")
    print(f"{lang}: {passed}/{len(status)} functions pass; cases {counts}")
    sys.exit(0 if counts["fail"] == 0 else 1)


if __name__ == "__main__":
    main()
