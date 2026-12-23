"""Tests that the gates written as a script or a Makefile target fail when they should."""

import json
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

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


def test_a_written_function_without_a_contract_fails(catalog: Callable[[], str], tmp_path: Path) -> None:
    status = {"cep.parse": "written", "cpf.isValid": "uncontracted"}
    for path in (tmp_path / "spec/catalog/functions").glob("*.json"):
        doc = json.loads(path.read_text())
        for f in doc:
            f["doc"] = status.get(f["id"], f["doc"])
        path.write_text(json.dumps(doc))
    errors = catalog()
    assert "cep.parse: written, but no contract has it" in errors
    assert "cpf.isValid: in a contract, so its doc status must be written" in errors


def test_a_rule_without_a_case_fails(catalog: Callable[[], str], tmp_path: Path) -> None:
    assert catalog() == ""
    path = tmp_path / "spec/domains/cpf/contract.json"
    doc = json.loads(path.read_text())
    doc["cases"] = [c for c in doc["cases"] if "cpf.R5" not in c["rules"]]
    path.write_text(json.dumps(doc))
    assert "cpf.R5: no case cites it" in catalog()
