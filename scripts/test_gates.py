"""Tests that the gates written as a script or a Makefile target fail when they should."""

import json
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def lean(tmp_path: Path) -> Callable[[str], int]:
    """Return a function that runs the Lean lint on a project with one source line."""
    shutil.copy(ROOT / "proofs/Makefile", tmp_path)
    for name in ("Brasil", "Evidence"):
        (tmp_path / name).mkdir()
        (tmp_path / f"{name}.lean").touch()

    def lint(line: str) -> int:
        (tmp_path / "Oracle.lean").write_text(line + "\n")
        return subprocess.run(["make", "-C", str(tmp_path), "lint"], capture_output=True, check=False).returncode

    return lint


@pytest.mark.parametrize(
    "line",
    [
        "theorem t : 1 = 2 := sorry",
        "axiom sneaky : 1 = 2",
        "opaque f : Nat",
        "@[implemented_by g] def f := 1",
        '@[extern "g"] def f := 1',
        "unsafe def f := 1",
        "theorem t : 1 = 1 := by native_decide",
    ],
)
def test_the_lean_lint_refuses_a_way_around_the_kernel(lean: Callable[[str], int], line: str) -> None:
    assert lean(line) != 0


def test_the_lean_lint_passes_a_plain_theorem(lean: Callable[[str], int]) -> None:
    assert lean("theorem t : 1 = 1 := rfl") == 0


@pytest.fixture
def catalog(tmp_path: Path) -> Callable[[], str]:
    """Return a function that runs the catalog check on a copy of the spec and gives its errors."""
    shutil.copytree(ROOT / "spec", tmp_path / "spec")

    def run() -> str:
        argv = ["python3", "-I", str(tmp_path / "spec/tools/catalog.py"), "--check"]
        return subprocess.run(argv, capture_output=True, text=True, check=False).stderr

    return run


def first_contract(tmp_path: Path) -> tuple[Path, dict[str, Any]]:
    """Return the first contract of the copy, whatever domain it is, so no test names a real function or rule."""
    path = min((tmp_path / "spec/domains").glob("*/contract.json"))
    return path, json.loads(path.read_text())


def test_a_written_function_without_a_contract_fails(catalog: Callable[[], str], tmp_path: Path) -> None:
    """A written doc whose contract no longer has the function fails, for any function."""
    path, doc = first_contract(tmp_path)
    op = next(iter(doc["functions"]))
    del doc["functions"][op]
    path.write_text(json.dumps(doc))
    assert f"{doc['domain']}.{op}: written, but no contract has it" in catalog()


def test_a_function_in_a_contract_needs_a_written_doc(catalog: Callable[[], str], tmp_path: Path) -> None:
    """A function a contract has must be written in the catalog, for any function."""
    _, doc = first_contract(tmp_path)
    target = f"{doc['domain']}.{next(iter(doc['functions']))}"
    for path in (tmp_path / "spec/catalog/functions").glob("*.json"):
        funcs = json.loads(path.read_text())
        for f in funcs:
            if f["id"] == target:
                f["doc"] = "uncontracted"
        path.write_text(json.dumps(funcs))
    assert f"{target}: in a contract, so its doc status must be written" in catalog()


def test_a_rule_without_a_case_fails(catalog: Callable[[], str], tmp_path: Path) -> None:
    """A rule that a case cites fails once no case cites it, for any rule."""
    assert catalog() == ""
    path, doc = first_contract(tmp_path)
    doc_only = {r["id"] for r in doc["rules"] if r.get("docOnly")}
    rule = next(r for c in doc["cases"] for r in c["rules"] if r not in doc_only)
    doc["cases"] = [c for c in doc["cases"] if rule not in c["rules"]]
    path.write_text(json.dumps(doc))
    assert f"{rule}: no case cites it" in catalog()
