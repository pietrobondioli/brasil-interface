# Copyright 2023-2026 Pietro Bondioli
"""Every spec case through respond(), the handler the eval program uses, judged as run.py judges it.

Property cases stay with the shared runner (tools/conformance/run.py).
"""

import json
import re
from pathlib import Path
from typing import Any

import pytest

from brasil_interface._eval import respond


def repo_root() -> Path:
    """Return the nearest ancestor of this file that has spec-draft/cases."""
    for parent in Path(__file__).resolve().parents:
        if (parent / "spec-draft" / "cases").is_dir():
            return parent
    msg = "spec-draft/cases not found above the test file"
    raise FileNotFoundError(msg)


def load_cases() -> list[dict[str, Any]]:
    """Every case in spec-draft/cases, except the property cases."""
    cases: list[dict[str, Any]] = []
    for path in sorted((repo_root() / "spec-draft" / "cases").glob("*.json")):
        cases += [c for c in json.loads(path.read_text())["cases"] if "property" not in c["expect"]]
    return cases


def passes(case: dict[str, Any], got: dict[str, object]) -> bool:
    """Return whether `got` meets the case, by the rules of tools/conformance/run.py check()."""
    expect = case["expect"]
    if "error" in expect:
        return got == {"error": {"kind": expect["error"]["kind"], "function": case["fn"]}}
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
