"""The contract interpreter behind the eval protocol (tools/conformance/PROTOCOL.md).

Usage: python3 -I tools/contract/eval.py   (JSON lines on stdin and stdout)
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import interp  # noqa: E402


def main() -> None:
    for line in sys.stdin:
        req = json.loads(line)
        try:
            out = {"returns": interp.call(req["fn"], req["args"], req.get("options") or {})}
        except interp.Error as e:
            out = {"error": {"kind": e.kind, "function": req["fn"]}}
        except interp.NotInContract as e:
            out = {"unknown": str(e)}
        sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
