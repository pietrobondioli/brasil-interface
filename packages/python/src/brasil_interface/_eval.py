# Copyright 2023-2026 Pietro Bondioli
"""Eval program for the shared conformance runner (tools/conformance/PROTOCOL.md).

One JSON request per stdin line, one JSON response per stdout line. Only BrasilInterfaceError
becomes `error`; anything else is `crash`. Run with `python -m brasil_interface._eval`.
"""

import json
import logging
import sys
import traceback
from collections.abc import Mapping, Sequence
from typing import Any

from brasil_interface._json import snake, to_json
from brasil_interface._registry import REGISTRY
from brasil_interface.errors import BrasilInterfaceError, ErrorKind

LOG = logging.getLogger(__name__)


def check_options(fn: str, given: Mapping[str, object], declared: Sequence[str]) -> None:
    """Refuse an option the function does not declare: invalid_argument (C-OPT-1)."""
    for key in given:
        if key not in declared:
            msg = f"{fn}: bad option {key!r}"
            raise BrasilInterfaceError(ErrorKind.INVALID_ARGUMENT, fn, msg)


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
        kwargs = {snake(k): v for k, v in options.items()}
        return {"returns": to_json(entry.call(req.get("args", []), kwargs))}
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
