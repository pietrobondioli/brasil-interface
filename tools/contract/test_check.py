"""The case runner: each expectation, the property path, and the report with its exit code."""

import json
from collections.abc import Callable
from pathlib import Path

import pytest

from tools.contract import check, interp
from tools.contract.interp import Obj


def cases_of(cases: list[Obj]) -> Callable[[str], Obj]:
    """Return a stand-in for interp.load that gives a domain with `cases`."""
    return lambda _domain: {"cases": cases}


def case(expect: Obj, fn: str = "cpf.isValid", args: list[object] | None = None) -> Obj:
    """Return a case with the given expectation."""
    return {"id": "t", "fn": fn, "args": args or ["17286809725"], "options": {}, "expect": expect}


def test_run_case_passes_a_returns_match() -> None:
    """A returns expectation that matches gives no reason."""
    assert check.run_case(case({"returns": True})) is None


def test_run_case_reports_a_returns_mismatch() -> None:
    """A returns expectation that does not match gives the reason."""
    assert check.run_case(case({"returns": False})) == "expected False, got True"


def test_run_case_matches_a_pattern() -> None:
    """A matches expectation passes on a full match and fails otherwise."""
    assert check.run_case(case({"matches": r"\d{11}"}, fn="cpf.parse", args=["172.868.097-25"])) is None
    assert check.run_case(case({"matches": r"x+"}, fn="cpf.parse", args=["172.868.097-25"])) == ("'17286809725' !~ x+")


def test_run_case_error_kind_match_and_mismatch() -> None:
    """A library error passes when its kind is expected, and fails with its kind otherwise."""
    assert check.run_case(case({"error": {"kind": "invalid_input"}}, fn="cpf.parse", args=["x"])) is None
    assert check.run_case(case({"error": {"kind": "invalid_check_digit"}}, fn="cpf.parse", args=["x"])) == (
        "raised invalid_input"
    )


def test_run_case_expected_error_but_got_a_value() -> None:
    """An error expectation with a value in its place fails and shows the value."""
    assert check.run_case(case({"error": {"kind": "invalid_input"}})) == "expected invalid_input, got True"


def test_run_case_reports_a_gap() -> None:
    """A case the contract cannot answer raises NotInContractError to the caller."""
    with pytest.raises(interp.NotInContractError):
        check.run_case(case({"returns": None}, fn="cnh.generate", args=[]))


def test_run_case_property_holds() -> None:
    """A property case runs through the property checker; a valid CPF generator holds."""
    assert check.run_case(case({"property": {"name": "generateIsValid"}}, fn="cpf.generate", args=[])) is None


def test_run_case_property_sees_library_errors() -> None:
    """A property call that the library refuses is answered as an error, not raised."""
    p = case({"property": {"name": "validIffValidFormatted"}}, fn="cpf.isValid", args=["abc"])
    assert check.run_case(p) is None


def test_answer_follows_the_eval_protocol() -> None:
    """The reply is `returns`, or `error` with the function that failed."""
    assert check.answer("cpf.isValid", ["17286809725"], {}) == {"returns": True}
    assert check.answer("cpf.parse", ["x"], {}) == {"error": {"kind": "invalid_input", "function": "cpf.parse"}}


def test_main_reports_gaps_failures_and_exits_one(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """One pass, one failure and one gap: each is printed, the summary counts them, and the exit is 1."""
    cases: list[Obj] = [{"id": "ok"}, {"id": "bad", "args": ["x"]}, {"id": "gap"}]

    def verdict(c: Obj) -> str | None:
        if c["id"] == "gap":
            msg = "needs prose"
            raise interp.NotInContractError(msg)
        return None if c["id"] == "ok" else "wrong"

    monkeypatch.setattr(interp, "load", cases_of(cases))
    monkeypatch.setattr(check, "run_case", verdict)
    with pytest.raises(SystemExit) as exit_info:
        check.main(["zz"])
    assert exit_info.value.code == 1
    assert capsys.readouterr().out == (
        "FAIL bad ['x']: wrong\ngap  gap: needs prose\n1 pass, 1 fail, 1 not answerable from the contract\n"
    )


def test_main_exits_zero_when_all_pass(monkeypatch: pytest.MonkeyPatch) -> None:
    """With no failures the exit status is 0."""

    def passes(_c: Obj) -> str | None:
        return None

    monkeypatch.setattr(interp, "load", cases_of([{"id": "ok"}]))
    monkeypatch.setattr(check, "run_case", passes)
    with pytest.raises(SystemExit) as exit_info:
        check.main(["zz"])
    assert exit_info.value.code == 0


def test_rule_text_problems_names_each_drift_in_both_languages(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A rule whose text differs from its row, or has no row, is reported once per language."""
    domain = tmp_path / "spec/domains/demo"
    domain.mkdir(parents=True)
    (domain / "rules.pt-br.md").write_text("| `demo.R1` | texto | x |\n| `demo.R2` | outro | x |\n", encoding="utf-8")
    (domain / "rules.en.md").write_text("| `demo.R1` | text | x |\n| `demo.R2` | other | x |\n", encoding="utf-8")
    rules = [
        {"id": "demo.R1", "text": {"pt-BR": "texto diferente", "en": "text"}},
        {"id": "demo.R2", "text": {"pt-BR": "outro", "en": "other changed"}},
        {"id": "demo.R3", "text": {"pt-BR": "x", "en": "x"}},
    ]
    (domain / "contract.json").write_text(json.dumps({"rules": rules}), encoding="utf-8")
    monkeypatch.setattr(interp, "ROOT", tmp_path)
    assert check.rule_text_problems() == [
        "demo.R1: pt-BR text in contract.json differs from rules.pt-br.md",
        "demo.R3: in contract.json, not in rules.pt-br.md",
        "demo.R2: en text in contract.json differs from rules.en.md",
        "demo.R3: in contract.json, not in rules.en.md",
    ]


def test_main_fails_on_a_rule_text_problem(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """A rule text that differs from its rules file makes the run exit 1 and say so."""
    monkeypatch.setattr(check, "rule_text_problems", lambda: ["demo.R1: en text in contract.json differs"])
    with pytest.raises(SystemExit) as exit_info:
        check.main([])
    assert exit_info.value.code == 1
    assert "FAIL rule text: demo.R1" in capsys.readouterr().out


def test_rule_text_problems_reports_a_missing_file_and_a_doubled_row(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A domain without its en rules file is reported, and a row listed twice is reported once."""
    domain = tmp_path / "spec/domains/demo"
    domain.mkdir(parents=True)
    (domain / "rules.pt-br.md").write_text("| `demo.R1` | texto | x |\n| `demo.R1` | texto | x |\n", encoding="utf-8")
    (domain / "contract.json").write_text(
        json.dumps({"rules": [{"id": "demo.R1", "text": {"pt-BR": "texto", "en": "text"}}]}), encoding="utf-8"
    )
    monkeypatch.setattr(interp, "ROOT", tmp_path)
    assert check.rule_text_problems() == [
        "demo: rules.en.md is missing",
        "demo.R1: row appears more than once in rules.pt-br.md",
    ]
