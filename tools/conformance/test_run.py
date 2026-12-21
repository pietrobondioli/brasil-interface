"""The shared runner: pass, fail, n/a, missing and the domain filter, end to end."""

import json
import runpy
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

from tools.conformance import run
from tools.conformance.evalproc import JSON

CPF: dict[str, object] = {
    "domain": "cpf",
    "package": "core",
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
    "package": "core",
    "cases": [{"id": "pis.isValid.0001", "fn": "pis.isValid", "args": ["x"], "expect": {"returns": True}}],
}
NETWORK = """
import json, urllib.request
for line in sys.stdin:
    options = json.loads(line)["options"]
    if options["baseUrl"] == "own":
        sys.stdout.write('{"returns": 0}\\n')
        sys.stdout.flush()
        continue
    with urllib.request.urlopen(options["baseUrl"].rstrip("/") + "/api/v1/localidades/regioes") as reply:
        size = len(json.load(reply))
    sys.stdout.write(json.dumps({"returns": size}) + "\\n")
    sys.stdout.flush()
"""
NOFN = """
import json
for line in sys.stdin:
    fn = json.loads(line)["fn"]
    sys.stdout.write(json.dumps({"crash": f"unknown function {fn}"}) + "\\n")
    sys.stdout.flush()
"""


@pytest.fixture
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Return a repo root with two case files, which the runner reads instead of the real ones."""
    root = tmp_path / "root"
    cases = root / "spec" / "cases"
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


def test_run_replays_the_network_cases_of_an_apis_package(
    root: Path,
    program: Callable[[str, str], list[str]],
    package: Callable[..., Path],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """An apis package gets only the network domains. A wrong answer or a wrong request fails the case.

    A case that must send no request keeps its own `baseUrl`.
    """

    def case(number: int, returns: int, base_url: str, fixture: str) -> dict[str, object]:
        return {
            "id": f"ibge.listRegions.{number}",
            "fn": "ibge.listRegions",
            "args": [],
            "options": {"baseUrl": base_url},
            "expect": {"returns": returns},
            "fixture": fixture,
        }

    cases = [case(1, 5, "x", "regioes"), case(2, 5, "x/", "regioes"), case(3, 4, "x", "regioes")]
    cases += [case(4, 27, "x", "estados-503-synthetic"), case(5, 0, "own", "sem-requisicao")]
    ibge = {"domain": "ibge", "package": "apis", "cases": cases}
    (root / "spec/cases/ibge.json").write_text(json.dumps(ibge))
    pkg = package("pkg", program("network.py", NETWORK), [], "apis")
    monkeypatch.setattr(sys, "argv", ["run", str(pkg), "--domains", "ibge"])
    with pytest.raises((SystemExit, RuntimeError)):
        run.main()
    out = capsys.readouterr().out
    assert "FAIL ibge.listRegions.3" in out
    assert "ibge.listRegions.1" not in out
    assert "ibge.listRegions.2" not in out
    assert "ibge.listRegions.5" not in out


@pytest.mark.parametrize(
    ("want", "got", "same"),
    [
        ({"kind": "upstream"}, {"kind": "upstream", "function": "f"}, True),
        ({"kind": "upstream"}, {"kind": "timeout", "function": "f"}, False),
        ({"kind": "upstream"}, {"kind": "upstream", "function": "g"}, False),
        ({"kind": "upstream"}, None, False),
        ({"kind": "rate_limited"}, {"kind": "rate_limited", "function": "f", "retryAfter": 30}, True),
        ({"kind": "rate_limited", "retryAfter": 30}, {"kind": "rate_limited", "function": "f", "retryAfter": 29}, True),
        ({"kind": "rate_limited", "retryAfter": 30}, {"kind": "rate_limited", "function": "f", "retryAfter": 5}, False),
        ({"kind": "rate_limited", "retryAfter": 30}, {"kind": "rate_limited", "function": "f"}, False),
        ({"kind": "rate_limited", "retryAfter": None}, {"kind": "rate_limited", "function": "f"}, True),
    ],
)
def test_same_error_compares_kind_function_and_retry_after(want: dict[str, JSON], got: JSON, *, same: bool) -> None:
    """A Retry-After may be off by the time the reply took. It counts only when the case names it."""
    assert run.same_error(want, got, "f") is same


def test_run_prints_help_when_run_as_a_script(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Running the module as __main__ reaches main, which parses arguments."""
    monkeypatch.setattr(sys, "argv", ["run", "--help"])
    with pytest.raises(SystemExit) as exc:
        runpy.run_path(run.__file__, run_name="__main__")
    assert exc.value.code == 0
    assert "usage" in capsys.readouterr().out
