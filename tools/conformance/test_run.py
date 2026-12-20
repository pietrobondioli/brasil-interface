"""The shared runner: pass, fail, n/a, missing and the domain filter, end to end."""

import json
import runpy
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

from tools.conformance import run

CPF: dict[str, object] = {
    "domain": "cpf",
    "cases": [
        {"id": "cpf.isValid.0001", "fn": "cpf.isValid", "args": ["52998224725"], "expect": {"returns": True}},
        {"id": "cpf.parse.0001", "fn": "cpf.parse", "args": [""], "expect": {"error": {"kind": "invalid_input"}}},
        {
            "id": "cpf.format.0001",
            "fn": "cpf.format",
            "args": ["52998224725"],
            "expect": {"matches": r"^\d{3}\.\d{3}\.\d{3}-\d{2}$"},
        },
        {
            "id": "cpf.generate.0001",
            "fn": "cpf.generate",
            "args": [],
            "expect": {"property": {"name": "generateIsValid"}},
        },
        {
            "id": "cpf.isValid.0002",
            "fn": "cpf.isValid",
            "args": ["1"],
            "expect": {"returns": True},
            "tags": ["bad-option-value"],
        },
    ],
}
PIS: dict[str, object] = {
    "domain": "pis",
    "cases": [{"id": "pis.isValid.0001", "fn": "pis.isValid", "args": ["x"], "expect": {"returns": True}}],
}
NOFN = """
import json
for line in sys.stdin:
    fn = json.loads(line)["fn"]
    sys.stdout.write(json.dumps({"crash": f"unknown function {fn}"}) + "\\n")
    sys.stdout.flush()
"""


@pytest.fixture
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Return a repo root with two case files, which the runner reads instead of spec-draft."""
    root = tmp_path / "root"
    cases = root / "spec-draft" / "cases"
    cases.mkdir(parents=True)
    (cases / "cpf.json").write_text(json.dumps(CPF))
    (cases / "pis.json").write_text(json.dumps(PIS))
    monkeypatch.setattr(run, "ROOT", root)
    return root


def test_run_reports_each_failure_and_exits_1(
    root: Path,
    contract: list[str],
    package: Callable[[str, list[str], list[str]], Path],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Every domain runs; a wrong expectation prints FAIL and fails the run."""
    pkg = package("pkg", contract, ["bad-option-value"])
    monkeypatch.setattr(sys, "argv", ["run", str(pkg)])
    with pytest.raises(SystemExit) as exc:
        run.main()
    assert exc.value.code == 1
    assert "FAIL pis.isValid.0001" in capsys.readouterr().out
    results = json.loads((root / "results" / "pkg.json").read_text())
    assert results["functions"] == {
        "cpf.format": "pass",
        "cpf.generate": "pass",
        "cpf.isValid": "pass",
        "cpf.parse": "pass",
        "pis.isValid": "fail",
    }
    assert results["cases"] == {"pass": 4, "fail": 1, "n/a": 1}


def test_run_domains_filter_skips_other_domains(
    root: Path,
    contract: list[str],
    package: Callable[[str, list[str], list[str]], Path],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """With --domains, the other domain's cases are not run and the run passes."""
    pkg = package("pkg", contract, ["bad-option-value"])
    monkeypatch.setattr(sys, "argv", ["run", str(pkg), "--domains", "cpf"])
    with pytest.raises(SystemExit) as exc:
        run.main()
    assert exc.value.code == 0
    results = json.loads((root / "results" / "pkg.json").read_text())
    assert "pis.isValid" not in results["functions"]


def test_run_marks_crashing_functions_missing(
    root: Path,
    program: Callable[[str, str], list[str]],
    package: Callable[[str, list[str], list[str]], Path],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A library that does not know a function marks it missing, not fail."""
    pkg = package("pkg", program("nofn.py", NOFN), [])
    monkeypatch.setattr(sys, "argv", ["run", str(pkg), "--domains", "cpf"])
    with pytest.raises(SystemExit) as exc:
        run.main()
    assert exc.value.code == 1
    results = json.loads((root / "results" / "pkg.json").read_text())
    assert results["functions"]["cpf.isValid"] == "missing"


def test_run_prints_help_when_run_as_a_script(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Running the module as __main__ reaches main, which parses arguments."""
    monkeypatch.setattr(sys, "argv", ["run", "--help"])
    with pytest.raises(SystemExit) as exc:
        runpy.run_path(run.__file__, run_name="__main__")
    assert exc.value.code == 0
    assert "usage" in capsys.readouterr().out
