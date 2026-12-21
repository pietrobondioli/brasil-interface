"""The spec evaluator as an oracle, through `interp.call`."""

from pathlib import Path

import pytest

from tools.contract import interp, reference


def test_call_answers_a_pilot_function_from_the_spec_evaluator() -> None:
    """A value comes back as is, and an error is raised with its kind."""
    assert interp.call("municipality.getCodeByName", ["sao paulo", "SP"]) == "3550308"
    with pytest.raises(interp.Error, match="invalid_argument"):
        interp.call("municipality.getCodeByName", ["sao paulo", "XX"])


def test_evaluator_refuses_a_file_that_is_not_python(monkeypatch: pytest.MonkeyPatch) -> None:
    """A wrong path stops with its name."""
    monkeypatch.setattr(reference, "SCRIPT", Path("descriptor.txt"))
    with pytest.raises(ImportError, match=r"cannot load descriptor\.txt"):
        reference.evaluator.__wrapped__()
