"""The contract interpreter behind the eval protocol (tools/conformance/PROTOCOL.md).

Usage: python3 -E -s -m tools.contract.eval   (JSON lines on stdin and stdout)
"""

import json
import sys
from typing import Any, cast

from tools.contract import interp


def options_of(req: dict[str, Any]) -> dict[str, Any]:
    """Return the options of a request: none for a null (C-OPT-2), invalid_argument for another non-object (C-OPT-1)."""
    options = req.get("options")
    if options is None:
        return {}
    if not isinstance(options, dict):
        raise interp.Error(kind="invalid_argument")
    return cast("dict[str, Any]", options)


def main() -> None:
    """Answer each request line on stdin with one response line on stdout."""
    for line in sys.stdin.buffer:
        req = json.loads(line)
        try:
            out = {"returns": interp.call(req["fn"], req["args"], options_of(req))}
        except interp.Error as e:
            out = {"error": {"kind": e.kind, "function": req["fn"]}}
        except interp.NotInContractError as e:
            out = {"unknown": str(e)}
        sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
