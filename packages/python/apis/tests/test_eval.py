# Copyright 2023-2026 Pietro Bondioli
"""The eval adapter: protocol replies for the conformance runner (tools/conformance/PROTOCOL.md)."""

import io
import json
import runpy
import sys

import pytest

from brasil_interface_apis import _eval, bcb_sgs
from brasil_interface_apis._eval import respond
from brasil_interface_apis.errors import BrasilInterfaceApiError


def test_unknown_function_is_crash() -> None:
    """An unknown function id is a crash, never an error."""
    assert respond(b'{"fn": "ibge.nope"}') == {"crash": "unknown function: ibge.nope"}


def test_library_error_becomes_error_object() -> None:
    """A bad argument is invalid_argument, raised before any request, with its C-ERR-3 fields."""
    got = respond(b'{"fn": "bcbSgs.getSeries", "args": [0, "2024-01-01", "2024-01-02"]}')
    assert got == {
        "error": {
            "kind": "invalid_argument",
            "function": "bcbSgs.getSeries",
            "message": "bcbSgs.getSeries: code must be 1 or more",
            "rule": "bcbSgs.R1",
            "field": "code",
        },
    }


def test_the_error_has_its_message_as_a_field() -> None:
    """The five fields of C-ERR-3 are public (C-ERR-4)."""
    with pytest.raises(BrasilInterfaceApiError) as caught:
        bcb_sgs.get_series(0, "2024-01-01", "2024-01-02")
    assert caught.value.message == str(caught.value) == "bcbSgs.getSeries: code must be 1 or more"


def test_unknown_option_is_invalid_argument() -> None:
    """An option the function does not declare is invalid_argument naming it (C-OPT-1)."""
    got = respond(b'{"fn": "ibge.listStates", "options": {"nope": 1}}')
    error = got["error"]
    assert isinstance(error, dict)
    assert (error["kind"], error["field"]) == ("invalid_argument", "nope")


def test_options_that_are_not_an_object_are_invalid_argument() -> None:
    """An options value that is not a JSON object names `options` (C-OPT-1)."""
    got = respond(b'{"fn": "ibge.listStates", "options": "baseUrl"}')
    error = got["error"]
    assert isinstance(error, dict)
    assert (error["kind"], error["field"]) == ("invalid_argument", "options")


def test_a_crash_inside_the_call_is_crash() -> None:
    """A missing argument raises TypeError, which is a crash, not an error."""
    assert "crash" in respond(b'{"fn": "bcbSgs.getSeries"}')


def test_line_that_is_not_json_is_crash() -> None:
    """Invalid JSON on the line is a crash."""
    assert "crash" in respond(b"not json")


def test_program_answers_each_line_and_skips_blank_ones(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Each stdin line gets one reply on stdout; blank lines are skipped."""
    lines = (
        b'{"fn": "ibge.nope"}\n\n'
        b'{"fn": "bcbSgs.getSeries", "args": [0, "2024-01-01", "2024-01-02"]}\n'
    )
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(lines)))
    runpy.run_path(_eval.__file__, run_name="__main__")
    replies = capsys.readouterr().out.splitlines()
    assert replies == [
        '{"crash": "unknown function: ibge.nope"}',
        json.dumps(respond(b'{"fn": "bcbSgs.getSeries", "args": [0, "2024-01-01", "2024-01-02"]}')),
    ]
