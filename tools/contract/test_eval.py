"""The eval protocol: one JSON request per line in, one JSON response per line out."""

import io
import json
import runpy
import sys

import pytest

from tools.contract import eval as contract_eval

REQUESTS = (
    '{"fn": "cpf.isValid", "args": ["52998224725"]}\n'
    '{"fn": "cpf.parse", "args": ["x"]}\n'
    '{"fn": "cnh.generate", "args": []}\n'
)
RESPONSES = [
    {"returns": True},
    {"error": {"kind": "invalid_input", "function": "cpf.parse"}},
    {"unknown": "descriptor type custom (Brasil.Cnh.checkDigits) is only executable in Lean"},
]


def test_main_answers_each_line(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """Each request gives a return, a library error, or an unknown, in order."""
    monkeypatch.setattr(sys, "stdin", io.StringIO(REQUESTS))
    contract_eval.main()
    lines = capsys.readouterr().out.splitlines()
    assert [json.loads(line) for line in lines] == RESPONSES


def test_module_runs_as_a_script(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """Run as `python -m tools.contract.eval`, the module answers from stdin."""
    monkeypatch.delitem(sys.modules, "tools.contract.eval")  # run it fresh, as python -m would
    monkeypatch.setattr(sys, "stdin", io.StringIO(REQUESTS))
    runpy.run_module("tools.contract.eval", run_name="__main__")
    assert [json.loads(line) for line in capsys.readouterr().out.splitlines()] == RESPONSES


def test_bad_json_line_is_not_answered(monkeypatch: pytest.MonkeyPatch) -> None:
    """A line that is not JSON stops the program: it is not guessed at."""
    monkeypatch.setattr(sys, "stdin", io.StringIO("not json\n"))
    with pytest.raises(json.JSONDecodeError):
        contract_eval.main()
