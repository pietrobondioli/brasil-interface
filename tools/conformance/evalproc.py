"""A running eval program (PROTOCOL.md)."""

import json
import subprocess


class EvalProc:
    def __init__(self, argv: list[str], cwd: str | None = None):
        self.p = subprocess.Popen(
            argv, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8", bufsize=1
        )

    def call(self, fn: str, args: list, options: dict | None = None) -> dict:
        assert self.p.stdin and self.p.stdout
        self.p.stdin.write(json.dumps({"fn": fn, "args": args, "options": options or {}}, ensure_ascii=False) + "\n")
        self.p.stdin.flush()
        line = self.p.stdout.readline()
        if not line:
            raise RuntimeError(f"eval program exited (code {self.p.poll()}) on {fn} {args!r}")
        return json.loads(line)

    def close(self) -> None:
        if self.p.stdin:
            self.p.stdin.close()
        self.p.wait(timeout=30)
