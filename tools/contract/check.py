"""Run every contract case through the interpreter. Reports cases the contract alone cannot answer.

Usage: python3 -E -s -m tools.contract.check [domain ...]
"""

import re
import sys
from typing import Any, cast

from tools.conformance import properties
from tools.conformance.evalproc import JSON, Response
from tools.contract import interp, reference


def answer(fn: str, args: list[JSON], opts: dict[str, JSON] | None) -> Response:
    """Answer a property's call the way the eval protocol does: `returns`, or `error` for the library's errors."""
    try:
        return {"returns": cast("JSON", interp.call(fn, args, opts))}
    except interp.Error as e:
        return {"error": {"kind": e.kind, "function": fn}}


def run_case(case: dict[str, Any]) -> str | None:
    """Return why `case` fails, or None when the interpreter gives the expected answer."""
    fn, args, opts, exp = case["fn"], case["args"], case.get("options", {}), case["expect"]
    if "property" in exp:
        return properties.check(answer, exp["property"]["name"], fn, args, opts)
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


RULE_ROW = re.compile(r"^\| `([A-Za-z0-9]+\.R[0-9]+)` \| (.*?) \| ")
RULES_FILES = (("pt-BR", "rules.pt-br.md"), ("en", "rules.en.md"))


def rule_text_problems() -> list[str]:
    """Each domain has both rules files, each row appears once, and each contract rule's text is its row.

    The text is checked in pt-BR and en. A rule row with no contract rule yet is not a text drift; the
    traceability check covers it.
    """
    problems: list[str] = []
    domains = interp.ROOT / "spec/domains"
    for contract in sorted(domains.glob("*/contract.json")):
        for _, name in RULES_FILES:
            if not (contract.parent / name).is_file():
                problems.append(f"{contract.parent.name}: {name} is missing")
    for lang, name in RULES_FILES:
        for md in sorted(domains.glob(f"*/{name}")):
            matches = [m for m in map(RULE_ROW.match, md.read_text(encoding="utf-8").splitlines()) if m]
            ids = [m.group(1) for m in matches]
            problems += [
                f"{rid}: row appears more than once in {name}" for rid in sorted({i for i in ids if ids.count(i) > 1})
            ]
            rows = {m.group(1): m.group(2) for m in matches}
            rules = {r["id"]: r.get("text", {}).get(lang) for r in interp.load(md.parent.name).get("rules", [])}
            for rid in sorted(rules):
                if rid not in rows:
                    problems.append(f"{rid}: in contract.json, not in {name}")
                elif rules[rid] != rows[rid]:
                    problems.append(f"{rid}: {lang} text in contract.json differs from {name}")
    return problems


def main(domains: list[str]) -> None:
    """Run the cases of each domain, print every gap and failure, and exit 1 when a case fails."""
    bad = gaps = ok = 0
    for d in domains:
        for case in interp.load(d)["cases"]:
            try:
                err = run_case(case)
            except interp.NotInContractError as e:
                gaps += 1
                sys.stdout.write(f"gap  {case['id']}: {e}\n")
                continue
            if err:
                bad += 1
                sys.stdout.write(f"FAIL {case['id']} {case['args']!r}: {err}\n")
            else:
                ok += 1
    for problem in rule_text_problems():
        bad += 1
        sys.stdout.write(f"FAIL rule text: {problem}\n")
    sys.stdout.write(f"{ok} pass, {bad} fail, {gaps} not answerable from the contract\n")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main(sys.argv[1:] or ["cpf", "cnpj", "pis", "cnh", "voterId", "renavam", *reference.DOMAINS])
