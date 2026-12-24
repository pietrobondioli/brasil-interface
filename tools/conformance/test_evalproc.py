"""EvalProc: one request per line in, one response per line out."""

from collections.abc import Callable

import pytest

from tools.conformance import evalproc
from tools.conformance.evalproc import EvalProc, core_of


def test_call_returns_each_parsed_response(contract: list[str]) -> None:
    """Each request gets the program's answer, in order, and close waits for exit."""
    ev = EvalProc(contract)
    assert ev.call("cpf.isValid", ["17286809725"]) == {"returns": True}
    assert ev.call("cpf.parse", [""]) == {"error": {"kind": "invalid_input", "function": "cpf.parse"}}
    ev.close()
    assert ev.p.returncode == 0


def test_call_raises_when_the_program_exits(program: Callable[[str, str], list[str]]) -> None:
    """A program that exits without answering makes call raise RuntimeError."""
    ev = EvalProc(program("quit.py", "sys.stdin.readline()\n"))
    with pytest.raises(RuntimeError, match="exited"):
        ev.call("cpf.isValid", ["1"])
    ev.close()


def test_close_raises_when_the_program_fails_at_the_end(program: Callable[[str, str], list[str]]) -> None:
    """An answer followed by a crash is not a pass."""
    ev = EvalProc(program("late.py", 'sys.stdin.readline()\nprint("{}", flush=True)\nsys.stdin.read()\nsys.exit(3)\n'))
    assert ev.call("cpf.isValid", ["1"]) == {}
    with pytest.raises(RuntimeError, match="exited with code 3"):
        ev.close()


def test_call_kills_a_program_that_does_not_answer(
    program: Callable[[str, str], list[str]], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A hung program is an error after ANSWER_LIMIT, not a job that never ends."""
    monkeypatch.setattr(evalproc, "ANSWER_LIMIT", 0.2)
    ev = EvalProc(program("hang.py", "import time\ntime.sleep(60)\n"))
    with pytest.raises(RuntimeError, match=r"no answer in 0\.2 s"):
        ev.call("cpf.isValid", ["1"])
    assert ev.p.wait(timeout=5) != 0


def test_core_of_keeps_only_the_kind_and_the_function_of_an_error() -> None:
    """A message, a rule and a field are the library's own; a value is compared whole."""
    bare = core_of({"error": {"kind": "invalid_input", "function": "f"}})
    assert core_of({"error": {"kind": "invalid_input", "function": "f", "message": "m", "field": "value"}}) == bare
    assert core_of({"error": {"kind": "invalid_input", "function": "g"}}) != bare
    assert core_of({"returns": "x"}) == {"returns": "x"}
