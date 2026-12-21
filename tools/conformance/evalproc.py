"""A running eval program (PROTOCOL.md)."""

import json
import subprocess
from collections.abc import Callable
from typing import IO, NotRequired, TypedDict, cast

type JSON = str | int | float | bool | list[JSON] | dict[str, JSON] | None


class ErrorBody(TypedDict):
    """The library's own error: its kind and the function it came from."""

    kind: str
    function: str
    retryAfter: NotRequired[int]


class Response(TypedDict, total=False):
    """One response line: returns, error or crash; unknown only from the contract oracle."""

    returns: JSON
    error: ErrorBody
    crash: str
    unknown: str


type Call = Callable[[str, list[JSON], dict[str, JSON] | None], Response]


class Conformance(TypedDict):
    """A package's conformance.json."""

    eval: list[str]
    package: NotRequired[str]
    na_tags: NotRequired[list[str]]


class EvalProc:
    """An eval program child process: one JSON request per stdin line, one response per stdout line."""

    def __init__(self, argv: list[str], cwd: str | None = None) -> None:
        """Start the eval program in `cwd`."""
        self.p = subprocess.Popen(
            argv, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8", bufsize=1
        )
        self.stdin = cast("IO[str]", self.p.stdin)
        self.stdout = cast("IO[str]", self.p.stdout)

    def call(self, fn: str, args: list[JSON], options: dict[str, JSON] | None = None) -> Response:
        """Send one request and return the parsed response line."""
        self.stdin.write(json.dumps({"fn": fn, "args": args, "options": options or {}}, ensure_ascii=False) + "\n")
        self.stdin.flush()
        line = self.stdout.readline()
        if not line:
            msg = f"eval program exited (code {self.p.poll()}) on {fn} {args!r}"
            raise RuntimeError(msg)
        return cast("Response", json.loads(line))

    def close(self) -> None:
        """Close the request stream and wait for the program to exit."""
        self.stdin.close()
        self.p.wait(timeout=30)
