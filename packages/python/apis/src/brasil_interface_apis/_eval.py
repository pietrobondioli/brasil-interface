# Copyright 2023-2026 Pietro Bondioli
"""Eval program for the shared conformance runner (tools/conformance/PROTOCOL.md).

One JSON request per stdin line, one JSON response per stdout line. Only BrasilInterfaceApiError
becomes `error`; anything else is `crash`. Run with `python -m brasil_interface_apis._eval`.
"""

import json
import logging
import sys
import traceback
from collections.abc import Mapping, Sequence
from typing import Any, cast

from brasil_interface_apis._json import to_json
from brasil_interface_apis._registry import REGISTRY
from brasil_interface_apis.errors import BrasilInterfaceApiError, bad_argument

LOG = logging.getLogger(__name__)


def _snake(name: str) -> str:
    """Return a lowerCamel option name as snake_case: `baseUrl` gives `base_url`."""
    return "".join("_" + c.lower() if c.isupper() else c for c in name)


def check_options(fn: str, given: Mapping[str, object], declared: Sequence[str]) -> None:
    """Raise invalid_argument for an option the function does not declare (C-OPT-1)."""
    for key in given:
        if key not in declared:
            raise bad_argument(fn, key, "C-OPT-1", f"unknown option {key}")


def options_of(fn: str, value: object) -> dict[str, Any]:
    """Return a request's options, none for null, or raise invalid_argument (C-OPT-1, C-OPT-2)."""
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise bad_argument(fn, "options", "C-OPT-1", "options must be an object")
    return cast("dict[str, Any]", value)


def _error_reply(e: BrasilInterfaceApiError) -> dict[str, object]:
    error: dict[str, object] = {
        "kind": e.kind.value,
        "function": e.function,
        "message": e.message,
        "rule": e.rule,
        "field": e.field,
    }
    if e.retry_after is not None:
        error["retryAfter"] = e.retry_after
    return {"error": error}


def _number(text: str) -> float:
    """Read a JSON number with a point or an exponent. A whole one (2.0, 1e20) is an int."""
    number = float(text)
    return int(number) if number.is_integer() else number


def respond(line: bytes) -> dict[str, object]:
    """One request line in, one response object out (PROTOCOL.md)."""
    try:
        req: dict[str, Any] = json.loads(line, parse_float=_number)
        fn: str = req["fn"]
        entry = REGISTRY.get(fn)
        if entry is None:
            return {"crash": f"unknown function: {fn}"}
        args: list[Any] = req.get("args", [])
        if len(args) > entry.params:
            return {"refused": f"{fn} takes {entry.params} arguments, got {len(args)}"}
        given = options_of(fn, req.get("options", {}))
        check_options(fn, given, entry.options)
        kwargs = {_snake(k): v for k, v in given.items()}
        return {"returns": to_json(entry.call(args, kwargs))}
    except BrasilInterfaceApiError as e:
        return _error_reply(e)
    except Exception:
        LOG.exception("eval: unexpected exception")
        return {"crash": traceback.format_exc()}


def main() -> None:
    for line in sys.stdin.buffer:
        if line.strip():
            sys.stdout.write(json.dumps(respond(line)) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
