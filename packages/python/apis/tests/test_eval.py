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
    assert (error["kind"], error["field"], error["rule"]) == ("invalid_argument", "nope", "C-OPT-1")


def test_null_options_are_no_options() -> None:
    """A null options value means that no option is given (C-OPT-2): the bad argument answers."""
    got = respond(b'{"fn": "ibge.listMunicipalities", "args": ["XX"], "options": null}')
    error = got["error"]
    assert isinstance(error, dict)
    assert (error["rule"], error["field"]) == ("C-NORM-9", "uf")


def test_options_that_are_not_an_object_are_invalid_argument() -> None:
    """An options value that is not a JSON object names `options` and its function (C-OPT-1)."""
    got = respond(b'{"fn": "ibge.listStates", "options": "baseUrl"}')
    error = got["error"]
    assert isinstance(error, dict)
    assert (error["kind"], error["function"], error["field"], error["rule"]) == (
        "invalid_argument",
        "ibge.listStates",
        "options",
        "C-OPT-1",
    )


def test_a_request_without_args_is_an_empty_list() -> None:
    """Missing args are the empty list: the call fails on its own bad option, before any request."""
    got = respond(b'{"fn": "ibge.listStates", "options": {"baseUrl": "https:host"}}')
    error = got["error"]
    assert isinstance(error, dict)
    assert (error["kind"], error["field"]) == ("invalid_argument", "baseUrl")


def test_a_missing_args_list_reads_as_empty_not_as_none() -> None:
    """With no args, a function that needs one reads an empty list: IndexError, not TypeError."""
    got = respond(b'{"fn": "ibge.listMunicipalities", "options": {"baseUrl": "https:host"}}')
    assert "IndexError" in str(got["crash"])


def test_a_crash_inside_the_call_is_crash() -> None:
    """A missing argument raises TypeError, which is a crash, not an error."""
    assert "crash" in respond(b'{"fn": "bcbSgs.getSeries"}')


def test_more_arguments_than_the_function_takes_are_refused() -> None:
    """The adapter refuses the request: the library never sees it (PROTOCOL.md)."""
    assert respond(b'{"fn": "ibge.listStates", "args": ["x"]}') == {
        "refused": "ibge.listStates takes 0 arguments, got 1",
    }


@pytest.mark.parametrize(
    ("code", "rule"),
    [("433.0", "bcbSgs.R2"), ("433.5", "bcbSgs.R1"), ("1e20", "bcbSgs.R1")],
)
def test_a_whole_number_written_as_a_float_is_an_integer(code: str, rule: str) -> None:
    """433.0 is the code 433, so the bad date is what the reply names (DEC-336)."""
    got = respond(f'{{"fn": "bcbSgs.getSeries", "args": [{code}, "x", "2024-01-02"]}}'.encode())
    error = got["error"]
    assert isinstance(error, dict)
    assert error["rule"] == rule


def test_line_that_is_not_json_is_crash() -> None:
    """Invalid JSON on the line is a crash."""
    assert "crash" in respond(b"not json")


LINES = (
    b'{"fn": "ibge.nope"}\n\n{"fn": "bcbSgs.getSeries", "args": [0, "2024-01-01", "2024-01-02"]}\n'
)
REPLIES = [
    '{"crash": "unknown function: ibge.nope"}',
    json.dumps(respond(b'{"fn": "bcbSgs.getSeries", "args": [0, "2024-01-01", "2024-01-02"]}')),
]


def test_main_answers_each_line_and_skips_blank_ones(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Each stdin line gets one reply on stdout; blank lines are skipped."""
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(LINES)))
    _eval.main()
    assert capsys.readouterr().out.splitlines() == REPLIES


def test_running_the_module_starts_the_program(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Run as a module, the program reads stdin and answers it."""
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(LINES)))
    runpy.run_path(_eval.__file__, run_name="__main__")
    assert capsys.readouterr().out.splitlines() == REPLIES
