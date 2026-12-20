"""EvalProc: one request per line in, one response per line out."""

from collections.abc import Callable

import pytest

from tools.conformance.evalproc import EvalProc


def test_call_returns_each_parsed_response(contract: list[str]) -> None:
    """Each request gets the program's answer, in order, and close waits for exit."""
    ev = EvalProc(contract)
    assert ev.call("cpf.isValid", ["52998224725"]) == {"returns": True}
    assert ev.call("cpf.parse", [""]) == {"error": {"kind": "invalid_input", "function": "cpf.parse"}}
    ev.close()
    assert ev.p.returncode == 0


def test_call_raises_when_the_program_exits(program: Callable[[str, str], list[str]]) -> None:
    """A program that exits without answering makes call raise RuntimeError."""
    ev = EvalProc(program("quit.py", "sys.stdin.readline()\n"))
    with pytest.raises(RuntimeError, match="exited"):
        ev.call("cpf.isValid", ["1"])
    ev.close()
