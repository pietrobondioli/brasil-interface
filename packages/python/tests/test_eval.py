# Copyright 2023-2026 Pietro Bondioli
"""The eval adapter: protocol responses for the conformance runner."""

import io
import json
import runpy
import sys
from typing import cast

import pytest

from brasil_interface import _eval, cpf
from brasil_interface._eval import respond
from brasil_interface.errors import BrasilInterfaceError


def ask(request: dict[str, object]) -> dict[str, object]:
    """Send one request line through the adapter and decode the response."""
    return cast("dict[str, object]", json.loads(json.dumps(respond(json.dumps(request).encode()))))


def test_returns_json_with_lower_camel_fields() -> None:
    """Records use the spec's lowerCamel field names (C-NAME-5)."""
    got = ask({"fn": "cpf.getInfo", "args": ["00000000191"]})
    assert got == {"returns": {"fiscalRegion": "1", "states": ["DF", "GO", "MS", "MT", "TO"]}}


def test_library_error_becomes_error_object() -> None:
    """Only the library error type becomes `error`."""
    got = ask({"fn": "cpf.parse", "args": ["123"]})
    assert got == {
        "error": {
            "kind": "invalid_input",
            "function": "cpf.parse",
            "message": "cpf.parse: value has the wrong shape",
            "rule": "cpf.R1",
            "field": None,
        },
    }


def test_the_error_has_its_message_as_a_field() -> None:
    """The five fields of C-ERR-3 are public (C-ERR-4)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        cpf.parse("123")
    assert caught.value.message == str(caught.value) == "cpf.parse: value has the wrong shape"


def test_unknown_function_is_crash() -> None:
    """An unknown function id is a crash, never an error."""
    assert "crash" in ask({"fn": "cpf.nope", "args": []})


def test_non_library_exception_is_crash() -> None:
    """A missing argument raises IndexError, which is a crash, not an error."""
    assert "crash" in ask({"fn": "cpf.isValid", "args": []})


def test_a_whole_number_written_as_a_float_is_an_integer() -> None:
    """2.0 is a count of 2, and 1e20 is a count past the calendar (DEC-336)."""
    line = '{"fn": "date.addBusinessDays", "args": ["2026-12-21", %s]}'
    assert respond((line % "2.0").encode()) == {"returns": "2026-12-23"}
    assert respond((line % "1e20").encode())["error"]


def test_more_arguments_than_the_function_takes_are_refused() -> None:
    """The adapter refuses the request: the library never sees it (PROTOCOL.md)."""
    got = respond(b'{"fn": "cpf.isValid", "args": ["72424561770", "x"]}')
    assert got == {"refused": "cpf.isValid takes 1 arguments, got 2"}


def test_line_that_is_not_json_is_crash() -> None:
    """Invalid JSON on the line is a crash."""
    assert "crash" in respond(b"not json")


def test_program_answers_each_line_and_skips_blank_ones(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Each stdin line gets one reply on stdout; blank lines are skipped."""
    lines = b'{"fn": "cpf.parse", "args": ["72424561770"]}\n\n{"fn": "nope", "args": []}\n'
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(lines)))
    runpy.run_path(_eval.__file__, run_name="__main__")
    replies = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert replies == [{"returns": "72424561770"}, {"crash": "unknown function: nope"}]


def test_args_and_options_default_to_empty() -> None:
    """A request may omit `args` and `options`."""
    assert respond(b'{"fn": "cpf.isValid", "args": ["72424561770"]}') == {"returns": True}
    assert "returns" in respond(b'{"fn": "cnh.generate"}')
    assert "returns" in respond(b'{"fn": "cpf.generate"}')


def test_unknown_option_key_is_invalid_argument() -> None:
    """An option the function does not take is invalid_argument, naming the key (C-OPT-1)."""
    got = ask({"fn": "cpf.format", "args": ["72424561770"], "options": {"mode": "strict"}})
    error = cast("dict[str, object]", got["error"])
    assert (error["kind"], error["function"], error["field"]) == (
        "invalid_argument",
        "cpf.format",
        "mode",
    )


def test_wrong_option_type_is_invalid_argument() -> None:
    """A bool option given as a string is invalid_argument, naming the option."""
    got = ask({"fn": "cpf.format", "args": ["72424561770"], "options": {"obfuscate": "yes"}})
    error = cast("dict[str, object]", got["error"])
    assert (error["kind"], error["field"]) == ("invalid_argument", "obfuscate")


def test_options_that_are_not_an_object_are_invalid_argument() -> None:
    """An options value that is not a JSON object names `options` (C-OPT-1)."""
    got = ask({"fn": "cpf.format", "args": ["72424561770"], "options": ["obfuscate"]})
    error = cast("dict[str, object]", got["error"])
    assert (error["kind"], error["field"]) == ("invalid_argument", "options")


def test_invalid_argument_names_its_field_in_the_reply() -> None:
    """A bad UF argument is invalid_argument with the argument's spec name as its field."""
    got = ask({"fn": "ie.isValid", "args": ["1", "XX"]})
    error = cast("dict[str, object]", got["error"])
    assert error["field"] == "uf"
    assert error["message"] == "ie.isValid: uf is not one of the 27 codes"
