"""The contract interpreter behind the eval protocol (tools/conformance/PROTOCOL.md).

Usage: python3 -E -s -m tools.contract.eval   (JSON lines on stdin and stdout)
"""

import json
import sys

from tools.contract import interp


def main() -> None:
    """Answer each request line on stdin with one response line on stdout."""
    for line in sys.stdin:
        req = json.loads(line)
        try:
            out = {"returns": interp.call(req["fn"], req["args"], req.get("options") or {})}
        except interp.Error as e:
            out = {"error": {"kind": e.kind, "function": req["fn"]}}
        except interp.NotInContractError as e:
            out = {"unknown": str(e)}
        sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
