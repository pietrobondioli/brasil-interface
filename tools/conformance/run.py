"""Shared conformance runner: every case in spec/cases through one language's eval program.

A package whose conformance.json says `"package": "apis"` gets the network domains, plus the error replies in
tools/replay/cases; any other package gets the core domains. Network cases run against tools/replay/server.py.

Usage: python3 -E -s -m tools.conformance.run packages/<lang>[/apis] [--domains cpf,cnpj]
Writes results/<lang>.json: {"functions": {id: pass|fail|missing|n/a}, "cases": {...}}.
Exit 1 on any failing case or missing function, when no case ran, or when a named domain has no case.
"""

import argparse
import json
import queue
import re
import sys
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import NotRequired, TypedDict, cast

from tools.conformance import properties
from tools.conformance.evalproc import JSON, Conformance, EvalProc
from tools.replay import server

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CASE_DIRS = ("spec/cases", "tools/replay/cases")
NO_REQUEST = "sem-requisicao"  # the fixture of the cases a client refuses before any request
# The reserved tags a language may list in na_tags (contract-format.md section 6). Any other tag would skip cases.
NA_TAGS = {"bad-option-value", "dynamic-only", "library-resend", "unknown-option"}
RETRY_AFTER_SLACK = 2  # seconds: a Retry-After date is read a moment after the server wrote it
WORKERS = 8  # eval processes that run cases at once


class Expect(TypedDict, total=False):
    """What a case expects: one of returns, error, matches or property."""

    returns: JSON
    error: dict[str, JSON]
    matches: str
    property: dict[str, str]


class Case(TypedDict):
    """One case in spec/cases."""

    id: str
    fn: str
    args: list[JSON]
    options: NotRequired[dict[str, JSON] | None]
    tags: NotRequired[list[str]]
    fixture: NotRequired[str]
    expect: Expect


class CaseFile(TypedDict):
    """One file in spec/cases: a domain, the package that ships it and its cases."""

    domain: str
    package: str
    cases: list[Case]


def same_error(want: dict[str, JSON], got: JSON, fn: str, *, oracle: bool = False) -> bool:
    """Return whether an error reply is the wanted one: kind, function, rule (DEC-338), and `retryAfter` if named.

    An oracle is not a library: its errors have no rule.
    """
    if not isinstance(got, dict) or (got.get("kind"), got.get("function")) != (want["kind"], fn):
        return False
    if not oracle and got.get("rule") != want["rule"]:
        return False
    after, seen = want.get("retryAfter"), got.get("retryAfter")
    if isinstance(after, int) and isinstance(seen, int):
        return abs(after - seen) <= RETRY_AFTER_SLACK
    return "retryAfter" not in want or after == seen


def argument_names(node: object) -> set[str]:
    """Return every argument, option and record field name in a contract: what an error's `field` may be."""
    if isinstance(node, list):
        return {name for item in cast("list[object]", node) for name in argument_names(item)}
    if not isinstance(node, dict):
        return set()
    parts = cast("dict[str, object]", node)
    own = {cast("str", parts["name"])} if "name" in parts and "type" in parts else set[str]()
    return own.union(*(argument_names(v) for v in parts.values()))


def field_names(case: Case) -> set[str]:
    """Return the names an error of a case may give as its `field` (C-ERR-4), an unknown key it passes included."""
    domain, op = case["fn"].split(".")
    contract = json.loads((ROOT / "spec/domains" / domain / "contract.json").read_text(encoding="utf-8"))
    record = {name for fields in contract.get("types", {}).values() for name in fields}
    given = {key for arg in case["args"] if isinstance(arg, dict) for key in arg}
    return argument_names(contract["functions"][op]) | record | given | {*(case.get("options") or {}), "options"}


def misshapen(error: dict[str, JSON], allowed: set[str]) -> str | None:
    """Say what an error reply lacks of the C-ERR-3 fields, or None."""
    if not (isinstance(error.get("message"), str) and error["message"]):
        return "the error has no message"
    if not {"rule", "field"} <= error.keys():
        return "the error has no rule or no field"
    if error["rule"] is None:
        return "the error has no rule"
    if not re.fullmatch(r"[a-z][A-Za-z0-9]*\.R\d+|C-[A-Z]+-\d+", str(error["rule"])):
        return f"{error['rule']!r} is not a rule id"
    if error["field"] is None:
        return "an invalid_argument names its field" if error.get("kind") == "invalid_argument" else None
    return None if error["field"] in allowed else f"{error['field']!r} is not an argument of the function"


def replayed(ev: EvalProc, case: Case, replay: server.Server, *, oracle: bool = False) -> str | None:
    """Run a network case against the replay server: None when it passes, else the reason.

    A case that must send no request keeps a `baseUrl` of its own.
    """
    key = f"{case['id']}/{case['fn'].split('.')[0]}/{case.get('fixture')}"
    given = case.get("options") or {}
    slash = "/" if str(given.get("baseUrl", "")).endswith("/") else ""
    url = {"baseUrl": f"{replay.url}/{key}{slash}"}
    options: dict[str, JSON] = {**url, **given} if case.get("fixture") == NO_REQUEST else {**given, **url}
    reason = check(ev, {**case, "options": options}, oracle=oracle)
    return replay.finish(key) or reason


def check(ev: EvalProc, case: Case, *, oracle: bool = False) -> str | None:
    """None when the case passes, else the reason. An oracle is not a library: its errors have only the kind."""
    fn, args, opts, exp = case["fn"], case["args"], case.get("options", {}), case["expect"]
    if "property" in exp:
        return properties.check(ev.call, exp["property"]["name"], fn, args, opts or {})
    r = ev.call(fn, args, opts)
    if "error" in exp:
        ok = r.keys() == {"error"} and same_error(exp["error"], cast("JSON", r.get("error")), fn, oracle=oracle)
        if not ok:
            return f"want error {exp['error']} from {fn}, got {r}"
        return None if oracle else misshapen(cast("dict[str, JSON]", r.get("error")), field_names(case))
    if "matches" in exp:
        ok = "returns" in r and isinstance(r["returns"], str) and re.fullmatch(exp["matches"], r["returns"])
        return None if ok else f"{r} !~ /{exp['matches']}/"
    want_returns = exp.get("returns")
    return None if r == {"returns": want_returns} else f"want {want_returns!r}, got {r}"


def evaluate(
    cases: list[Case], pkg: Path, conf: Conformance, replay: server.Server, *, oracle: bool
) -> Iterator[str | None]:
    """Yield the reason each case fails, or None, in order. The cases are independent: WORKERS eval processes run them.

    A network case sleeps in its retry waits, which is why they overlap. pool.map keeps the order, so the report reads
    as it did one case at a time.
    """
    procs = [EvalProc(conf["eval"], cwd=str(pkg)) for _ in range(WORKERS)]
    idle: queue.SimpleQueue[EvalProc] = queue.SimpleQueue()
    for proc in procs:
        idle.put(proc)

    def run_case(case: Case) -> str | None:
        ev = idle.get()
        try:
            return replayed(ev, case, replay, oracle=oracle) if "fixture" in case else check(ev, case, oracle=oracle)
        except (RuntimeError, OSError) as exc:  # an eval process that died (a broken pipe too): name the case
            msg = f"eval process died on case {case['id']}: {exc}"
            raise RuntimeError(msg) from exc
        finally:
            idle.put(ev)

    completed = False
    try:
        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            yield from pool.map(run_case, cases)
        completed = True
    finally:
        for proc in procs:
            try:
                proc.close()
            except (RuntimeError, OSError):
                if completed:  # otherwise a case error is on its way out, and it is the one to show
                    raise


def record(status: dict[str, str], counts: dict[str, int], case: Case, reason: str | None) -> None:
    """Count one case. A failure is printed, and marks its function as failing or missing."""
    fn = case["fn"]
    if status.get(fn, "n/a") == "n/a":
        status[fn] = "pass"
    if reason is None:
        counts["pass"] += 1
        return
    counts["fail"] += 1
    missing = "unknown function" in reason
    status[fn] = "missing" if missing and status[fn] != "fail" else "fail"
    args = json.dumps(case["args"], ensure_ascii=False)
    sys.stdout.write(f"FAIL {case['id']} {args} {case.get('options', {})}: {reason}\n")


def main() -> None:
    """Run every case of one package and write its results file."""
    ap = argparse.ArgumentParser()
    ap.add_argument("package")
    ap.add_argument("--domains", default="")
    a = ap.parse_args()
    pkg = (ROOT / a.package).resolve()
    conf = cast("Conformance", json.loads((pkg / "conformance.json").read_text()))
    oracle = conf.get("oracle", False)
    na_tags = set(conf.get("na_tags", []))
    if not na_tags <= NA_TAGS:
        sys.exit(f"{a.package}: na_tags that are not reserved: {sorted(na_tags - NA_TAGS)}")
    files = [f for d in CASE_DIRS for f in sorted((ROOT / d).glob("*.json"))]
    replay = server.start()
    want = {d for d in a.domains.split(",") if d}
    status: dict[str, str] = {}
    counts = {"pass": 0, "fail": 0, "n/a": 0}
    empty = set(want)
    todo: list[Case] = []
    for f in files:
        doc = cast("CaseFile", json.loads(f.read_text()))
        if doc["package"] != conf.get("package", "core") or (want and doc["domain"] not in want):
            continue
        for case in doc["cases"]:
            empty.discard(doc["domain"])
            if na_tags & set(case.get("tags", [])):
                status.setdefault(case["fn"], "n/a")
                counts["n/a"] += 1
                continue
            todo.append(case)
    for case, reason in zip(todo, evaluate(todo, pkg, conf, replay, oracle=oracle), strict=True):
        record(status, counts, case, reason)
    replay.shutdown()
    lang = f"{pkg.parent.name}-apis" if pkg.name == "apis" else pkg.name
    out = ROOT / "results" / f"{lang}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(
        json.dumps({"lang": lang, "functions": dict(sorted(status.items())), "cases": counts}, indent=1) + "\n"
    )
    passed = sum(1 for s in status.values() if s == "pass")
    sys.stdout.write(f"{lang}: {passed}/{len(status)} functions pass; cases {counts}\n")
    if empty or counts["pass"] + counts["fail"] == 0:
        sys.exit(f"{lang}: no case ran for {', '.join(sorted(empty)) or 'this package'}")
    sys.exit(0 if counts["fail"] == 0 else 1)


if __name__ == "__main__":
    main()
