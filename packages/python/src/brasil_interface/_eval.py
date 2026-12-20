# Copyright 2023-2026 Pietro Bondioli
"""Eval program for the shared conformance runner (tools/conformance/PROTOCOL.md).

One JSON request per stdin line, one JSON response per stdout line. Only BrasilInterfaceError
becomes `error`; anything else is `crash`. Run with `python -m brasil_interface._eval`.
"""

import dataclasses
import json
import logging
import sys
import traceback
from collections.abc import Mapping, Sequence
from typing import Any, cast

from brasil_interface._registry import REGISTRY
from brasil_interface.errors import BrasilInterfaceError, ErrorKind

LOG = logging.getLogger(__name__)


def _camel(name: str) -> str:
    head, *rest = name.split("_")
    return head + "".join(part.capitalize() for part in rest)


def to_json(value: object) -> object:
    """Turn records into lowerCamel objects (C-NAME-5) and tuples into lists."""
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {_camel(f.name): to_json(getattr(value, f.name)) for f in dataclasses.fields(value)}
    if isinstance(value, tuple | list):
        return [to_json(v) for v in cast("Sequence[object]", value)]
    return value


def check_options(fn: str, given: Mapping[str, object], allowed: Mapping[str, type]) -> None:
    """Unknown option keys and wrong JSON types are invalid_argument (C-OPT-1, C-OPT-2)."""
    for key, value in given.items():
        expected = allowed.get(key)
        if expected is None or not isinstance(value, expected):
            raise BrasilInterfaceError(
                ErrorKind.INVALID_ARGUMENT,
                fn,
                f"{fn}: bad option {key!r}",
            )


def respond(line: bytes) -> dict[str, object]:
    """One request line in, one response object out (PROTOCOL.md)."""
    try:
        req: dict[str, Any] = json.loads(line)
        fn: str = req["fn"]
        entry = REGISTRY.get(fn)
        if entry is None:
            return {"crash": f"unknown function: {fn}"}
        options: dict[str, Any] = req.get("options", {})
        check_options(fn, options, entry.options)
        return {"returns": to_json(entry.call(req.get("args", []), options))}
    except BrasilInterfaceError as e:
        return {"error": {"kind": e.kind.value, "function": e.function}}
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
