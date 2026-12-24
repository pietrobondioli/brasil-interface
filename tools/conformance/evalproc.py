"""A running eval program (PROTOCOL.md)."""

import json
import subprocess
import threading
from collections.abc import Callable
from typing import IO, NotRequired, TypedDict, cast

ANSWER_LIMIT = 120.0  # seconds: the longest a case takes is a few retries of a replayed request

type JSON = str | int | float | bool | list[JSON] | dict[str, JSON] | None


class ErrorBody(TypedDict):
    """The library's own error, with the fields of C-ERR-3. An oracle gives only the kind and the function."""

    kind: str
    function: str
    message: NotRequired[str]
    rule: NotRequired[str | None]
    field: NotRequired[str | None]
    retryAfter: NotRequired[int]


class Response(TypedDict, total=False):
    """One response line: returns, error, refused or crash; unknown only from the contract oracle."""

    returns: JSON
    error: ErrorBody
    crash: str
    refused: str
    unknown: str


def core_of(response: Response) -> JSON:
    """Return a response as it is compared: an error is its kind and function, whatever its other fields."""
    error = response.get("error")
    return cast("JSON", response) if error is None else {"error": [error.get("kind"), error.get("function")]}


type Call = Callable[[str, list[JSON], dict[str, JSON] | None], Response]


class Conformance(TypedDict):
    """A package's conformance.json."""

    eval: list[str]
    package: NotRequired[str]
    na_tags: NotRequired[list[str]]
    oracle: NotRequired[bool]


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
        """Send one request and return the parsed response line.

        Each request has raw CRs between its values, which JSON allows: a program must end a line at the LF only.
        """
        request = {"fn": fn, "args": args, "options": options}
        self.stdin.write(json.dumps(request, ensure_ascii=False, separators=(",\r", ": ")) + "\n")
        self.stdin.flush()
        watchdog = threading.Timer(ANSWER_LIMIT, self.p.kill)
        watchdog.start()
        line = self.stdout.readline()
        watchdog.cancel()
        if not line:
            msg = f"eval program exited, or gave no answer in {ANSWER_LIMIT:g} s, on {fn} {args!r}"
            raise RuntimeError(msg)
        return cast("Response", json.loads(line))

    def close(self) -> None:
        """Close the request stream and wait for the program to exit. A failure exit is an error."""
        self.stdin.close()
        code = self.p.wait(timeout=30)
        if code != 0:
            msg = f"eval program exited with code {code} after its last answer"
            raise RuntimeError(msg)
