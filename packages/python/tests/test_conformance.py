# Copyright 2023-2026 Pietro Bondioli
"""Every core spec case through respond(), the handler the eval program uses, judged as run.py does.

Property cases stay with the shared runner (tools/conformance/run.py). Network cases belong to apis.
"""

import json
import re
from pathlib import Path
from typing import Any

import pytest

from brasil_interface._eval import respond

PACKAGE = Path(__file__).resolve().parents[1]


def repo_root() -> Path:
    """Return the nearest ancestor of this file that has spec/cases."""
    for parent in Path(__file__).resolve().parents:
        if (parent / "spec" / "cases").is_dir():
            return parent
    msg = "spec/cases not found above the test file"
    raise FileNotFoundError(msg)


def load_cases() -> list[dict[str, Any]]:
    """Every core case in spec/cases, but no property case and no tag this language reports n/a."""
    na_tags = set(json.loads((PACKAGE / "conformance.json").read_text())["na_tags"])
    cases: list[dict[str, Any]] = []
    for path in sorted((repo_root() / "spec" / "cases").glob("*.json")):
        doc = json.loads(path.read_text())
        if doc["package"] != "core":
            continue
        cases += [
            c
            for c in doc["cases"]
            if "property" not in c["expect"] and not na_tags & set(c.get("tags", []))
        ]
    return cases


def passes(case: dict[str, Any], got: dict[str, object]) -> bool:
    """Return whether `got` meets the case, by the rules of tools/conformance/run.py check()."""
    expect = case["expect"]
    if "error" in expect:
        error = got.get("error")
        return isinstance(error, dict) and (error["kind"], error["function"]) == (
            expect["error"]["kind"],
            case["fn"],
        )
    if "matches" in expect:
        text = got.get("returns")
        return isinstance(text, str) and re.fullmatch(expect["matches"], text) is not None
    return got == {"returns": expect.get("returns")}


CASES = load_cases()


def test_finds_the_spec_cases() -> None:
    """An empty case list would pass every case vacuously."""
    assert CASES


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_case(case: dict[str, Any]) -> None:
    """One spec case through the eval handler."""
    line = json.dumps({"fn": case["fn"], "args": case["args"], "options": case.get("options", {})})
    got = respond(line.encode())
    assert passes(case, got), got
