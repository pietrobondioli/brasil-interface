"""Run every contract case through the interpreter. Reports cases the contract alone cannot answer.

Usage: python3 -I tools/contract/check.py [domain ...]
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import interp  # noqa: E402


def run_case(case):
    fn, args, opts, exp = case["fn"], case["args"], case.get("options", {}), case["expect"]
    if "satisfies" in exp:
        for _ in range(exp["satisfies"]["repeat"]):
            v = interp.call(fn, args, opts)
            if interp.call(exp["satisfies"]["fn"], [v]) is not True:
                return f"satisfies failed on {v!r}"
        return None
    if "roundTrip" in exp:
        f, g = exp["roundTrip"]["via"]
        got = interp.call(g, [interp.call(f, args, opts)])
        return None if got == args[0] else f"roundTrip gave {got!r}"
    try:
        got = interp.call(fn, args, opts)
    except interp.Error as e:
        if "error" in exp and exp["error"]["kind"] == e.kind:
            return None
        return f"raised {e.kind}"
    if "error" in exp:
        return f"expected {exp['error']['kind']}, got {got!r}"
    if "matches" in exp:
        return None if isinstance(got, str) and re.fullmatch(exp["matches"], got) else f"{got!r} !~ {exp['matches']}"
    return None if got == exp["returns"] else f"expected {exp['returns']!r}, got {got!r}"


def main(domains):
    bad = gaps = ok = 0
    for d in domains:
        for case in interp.load(d)["cases"]:
            try:
                err = run_case(case)
            except interp.NotInContract as e:
                gaps += 1
                print(f"gap  {case['id']}: {e}")
                continue
            if err:
                bad += 1
                print(f"FAIL {case['id']} {case['args']!r}: {err}")
            else:
                ok += 1
    print(f"{ok} pass, {bad} fail, {gaps} not answerable from the contract")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main(sys.argv[1:] or ["cpf", "cnpj", "pis", "cnh", "voterId", "renavam"])
