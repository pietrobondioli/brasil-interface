"""The shared runner: pass, fail, n/a, missing and the domain filter, end to end."""

import json
import re
import runpy
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

from tools.conformance import run
from tools.conformance.conftest import ROOT
from tools.conformance.evalproc import JSON, EvalProc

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
BARE = """
import json
for line in sys.stdin:
    error = {"kind": "invalid_input", "function": json.loads(line)["fn"]}
    sys.stdout.write(json.dumps({"error": error}) + "\\n")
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


@pytest.mark.parametrize(
    "case",
    [("core", "nope", "nope"), ("core", "cpf,nope", "nope"), ("typo", "", "this package")],
)
def test_run_fails_when_no_case_ran(
    root: Path,
    contract: list[str],
    package: Callable[..., Path],
    monkeypatch: pytest.MonkeyPatch,
    case: tuple[str, str, str],
) -> None:
    """A domain with no case and a package no case file names are failures, not empty passes."""
    ships, domains, named = case
    pkg = package("pkg", contract, ["bad-option-value"], ships)
    monkeypatch.setattr(sys, "argv", ["run", str(pkg), "--domains", domains])
    with pytest.raises(SystemExit) as exc:
        run.main()
    assert exc.value.code == f"pkg: no case ran for {named}"
    assert (root / "results/pkg.json").exists()


def test_run_fails_when_every_case_is_not_applicable(
    root: Path, contract: list[str], package: Callable[..., Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A case that is n/a did not run."""
    case = {"id": "x", "fn": "cpf.isValid", "args": [1], "expect": {"returns": False}, "tags": ["dynamic-only"]}
    (root / "spec/cases/cpf.json").write_text(json.dumps({"domain": "cpf", "package": "core", "cases": [case]}))
    pkg = package("pkg", contract, ["dynamic-only"])
    monkeypatch.setattr(sys, "argv", ["run", str(pkg), "--domains", "cpf"])
    with pytest.raises(SystemExit) as exc:
        run.main()
    assert exc.value.code == "pkg: no case ran for this package"


def test_run_rejects_a_tag_that_is_not_reserved(
    contract: list[str], package: Callable[..., Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A free-text tag in na_tags would skip cases that the language can run."""
    pkg = package("pkg", contract, ["dynamic-only", "slow"])
    monkeypatch.setattr(sys, "argv", ["run", str(pkg)])
    with pytest.raises(SystemExit) as exc:
        run.main()
    assert exc.value.code == f"{pkg}: na_tags that are not reserved: ['slow']"


def test_the_reserved_tags_are_those_of_the_spec() -> None:
    """`unconfirmed` is reserved too, but it says nothing about a language, so none may list it."""
    text = (ROOT / "spec/interface/contract-format.md").read_text(encoding="utf-8")
    table = text.split("Reserved `tags`")[1].split("`n/a` is not a skip")[0]
    assert set(re.findall(r"^\| `([a-z-]+)` \|", table, re.MULTILINE)) == run.NA_TAGS | {"unconfirmed"}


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


@pytest.mark.usefixtures("root")
def test_run_names_the_case_when_an_eval_process_dies(
    program: Callable[[str, str], list[str]],
    package: Callable[[str, list[str], list[str]], Path],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A process that dies on a case is reported with that case, not with its exit code at close."""
    pkg = package("pkg", program("dies.py", "sys.stdin.readline()\nsys.exit(3)\n"), [])
    monkeypatch.setattr(sys, "argv", ["run", str(pkg), "--domains", "cpf"])
    with pytest.raises(RuntimeError, match=r"^eval process died on case cpf\.") as exc:
        run.main()
    assert "exited, or gave no answer" in str(exc.value.__cause__)


@pytest.mark.usefixtures("root")
def test_run_names_the_case_when_a_request_hits_a_broken_pipe(
    program: Callable[[str, str], list[str]],
    package: Callable[[str, list[str], list[str]], Path],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Writing to a dead process raises a broken pipe, an OSError, not a RuntimeError: it names its case too."""
    pkg = package("pkg", program("ok.py", "from tools.contract.eval import main\nmain()\n"), [])

    def broken(*_args: object, **_kwargs: object) -> None:
        msg = "request"
        raise BrokenPipeError(msg)

    monkeypatch.setattr(run, "check", broken)
    monkeypatch.setattr(sys, "argv", ["run", str(pkg), "--domains", "cpf"])
    with pytest.raises(RuntimeError, match=r"^eval process died on case cpf\.") as exc:
        run.main()
    assert isinstance(exc.value.__cause__, BrokenPipeError)


@pytest.mark.usefixtures("root")
def test_run_shows_the_case_error_when_closing_a_process_also_fails(
    program: Callable[[str, str], list[str]],
    package: Callable[[str, list[str], list[str]], Path],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A close that fails too must not replace the case error on its way out."""
    pkg = package("pkg", program("ok.py", "from tools.contract.eval import main\nmain()\n"), [])
    close = EvalProc.close

    def broken(*_args: object, **_kwargs: object) -> None:
        msg = "request"
        raise BrokenPipeError(msg)

    def close_then_fail(self: EvalProc) -> None:
        close(self)
        msg = "close"
        raise BrokenPipeError(msg)

    monkeypatch.setattr(run, "check", broken)
    monkeypatch.setattr(EvalProc, "close", close_then_fail)
    monkeypatch.setattr(sys, "argv", ["run", str(pkg), "--domains", "cpf"])
    with pytest.raises(RuntimeError, match=r"^eval process died on case cpf\.") as exc:
        run.main()
    assert str(exc.value.__cause__) == "request"


@pytest.mark.usefixtures("root")
def test_run_fails_when_an_eval_process_crashes_after_its_last_answer(
    program: Callable[[str, str], list[str]],
    package: Callable[[str, list[str], list[str]], Path],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Every case passes, but the process exits 3 at the end: the run still fails."""
    pkg = package("pkg", program("late.py", "from tools.contract.eval import main\nmain()\nsys.exit(3)\n"), [])
    monkeypatch.setattr(sys, "argv", ["run", str(pkg), "--domains", "cpf"])
    with pytest.raises(RuntimeError, match="exited with code 3"):
        run.main()


def test_run_fails_a_library_whose_error_lacks_the_fields(
    root: Path,
    program: Callable[[str, str], list[str]],
    package: Callable[..., Path],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The right kind is not enough for a library. A function whose every case is n/a is n/a, not pass."""
    contract = root / "spec/domains/cpf/contract.json"
    contract.parent.mkdir(parents=True)
    contract.write_text(json.dumps({"functions": {"parse": {"params": [{"name": "value", "type": "string"}]}}}))
    parse = {"id": "cpf.parse.0001", "fn": "cpf.parse", "args": [""], "expect": {"error": {"kind": "invalid_input"}}}
    skipped = {
        "id": "cpf.format.0001",
        "fn": "cpf.format",
        "args": [1],
        "expect": {"returns": 1},
        "tags": ["dynamic-only"],
    }
    cases = {"domain": "cpf", "package": "core", "cases": [skipped, parse]}
    (root / "spec/cases/cpf.json").write_text(json.dumps(cases))
    pkg = package("pkg", program("bare.py", BARE), ["dynamic-only"], oracle=False)
    monkeypatch.setattr(sys, "argv", ["run", str(pkg), "--domains", "cpf"])
    with pytest.raises(SystemExit) as exc:
        run.main()
    assert exc.value.code == 1
    assert 'FAIL cpf.parse.0001 [""] {}: the error has no message' in capsys.readouterr().out
    results = json.loads((root / "results/pkg.json").read_text())
    assert results["functions"] == {"cpf.format": "n/a", "cpf.parse": "fail"}


ERROR: dict[str, JSON] = {"kind": "invalid_argument", "message": "bad", "rule": "C-NORM-9", "field": "uf"}


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({}, None),
        ({"rule": "date.R4"}, None),
        ({"rule": "C-NORM-9"}, None),
        ({"rule": None}, "the error has no rule"),
        ({"kind": "invalid_input", "field": None}, None),
        ({"message": ""}, "the error has no message"),
        ({"message": None}, "the error has no message"),
        ({"rule": "R4"}, "'R4' is not a rule id"),
        ({"field": None}, "an invalid_argument names its field"),
        ({"field": "state"}, "'state' is not an argument of the function"),
    ],
)
def test_misshapen_names_what_an_error_lacks(change: dict[str, JSON], reason: str | None) -> None:
    """Every field of C-ERR-4 is there and holds something a caller can use."""
    assert run.misshapen({**ERROR, **change}, {"uf"}) == reason


@pytest.mark.parametrize("missing", ["rule", "field"])
def test_misshapen_reports_a_missing_rule_or_field(missing: str) -> None:
    """Every error names its rule and its field (C-ERR-3, C-ERR-4): leaving either out is a failure."""
    error = {k: v for k, v in ERROR.items() if k != missing}
    assert run.misshapen(error, {"uf"}) == "the error has no rule or no field"


def test_field_names_are_the_parameters_the_options_and_the_record_fields() -> None:
    """An unknown option or record field that the case passes is a name too."""
    case: run.Case = {"id": "x", "fn": "pixCode.build", "args": [{"ammount": "1"}], "options": {"mod": 1}, "expect": {}}
    assert {"ammount", "mod", "options", "pixKey"} <= run.field_names(case)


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
        (
            {"kind": "invalid_input", "rule": "cbo.R2"},
            {"kind": "invalid_input", "function": "f", "rule": "cbo.R2"},
            True,
        ),
        (
            {"kind": "invalid_input", "rule": "cbo.R2"},
            {"kind": "invalid_input", "function": "f", "rule": "cbo.R1"},
            False,
        ),
        ({"kind": "invalid_input", "rule": "cbo.R2"}, {"kind": "invalid_input", "function": "f"}, False),
        ({"kind": "invalid_input"}, {"kind": "invalid_input", "function": "f", "rule": "cbo.R1"}, True),
    ],
)
def test_same_error_compares_kind_function_and_retry_after(want: dict[str, JSON], got: JSON, *, same: bool) -> None:
    """A Retry-After may be off by the time the reply took. A rule id counts only when the case names it (DEC-202)."""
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
