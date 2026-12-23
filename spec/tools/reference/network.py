"""Fixture replay for network cases (contract-format: network functions, DEC-82). CI never calls the network.

A fixture is a list of {request, response} in call order. The replay serves the responses and records a
harness failure when a request differs, comes past the end of the list, or the list is not used up.
An empty list means the call must raise before any request.
"""

import json
import re
from collections.abc import Callable
from decimal import Decimal
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from norm import JSON, RefError

RETRY = {502, 503, 504}  # C-NET-3: at most 2 retries, on these statuses (and network, timeout)
MAX_RETRIES = 2
OK_FIRST, OK_END = 200, 300  # the 2xx range
NOT_FOUND = 404
RATE_LIMITED = 429
Http = Callable[[str, str], tuple[int, dict[str, str], JSON]]


class Replay:
    """One fixture, served in call order."""

    def __init__(self, path: Path) -> None:
        """Load the exchanges of the fixture at `path`."""
        # parse_float: a number with a fraction or an exponent keeps its text (bcbPtax.R4, brasilApi.R18)
        self.exchanges: list[dict[str, Any]] = json.loads(Path(path).read_text(), parse_float=Decimal)
        self.used = 0
        self.failure: str | None = None

    def __call__(self, method: str, url: str) -> tuple[int, dict[str, str], JSON]:
        """Answer the next request of the fixture, or record why it does not match."""
        if self.used >= len(self.exchanges):
            self.failure = f"request {method} {url} past the end of the fixture"
            raise RefError(kind="harness")
        want = self.exchanges[self.used]["request"]
        if (want["method"], want["url"]) != (method, url):
            self.failure = f"request {method} {url}, fixture has {want['method']} {want['url']}"
            raise RefError(kind="harness")
        self.used += 1
        r = self.exchanges[self.used - 1]["response"]
        return r["status"], r.get("headers", {}), r.get("body")

    def leftover(self) -> str | None:
        """Return what the replay did not do, or None when every exchange was requested."""
        if self.failure:
            return self.failure
        if self.used != len(self.exchanges):
            return f"{len(self.exchanges) - self.used} fixture exchange(s) not requested"
        return None


def base_url(opts: dict[str, Any], default: str) -> str:
    """Check the C-NET-2 client options and return the base URL without its final slash.

    A timeout of 0 or less, a baseUrl that is not an absolute http(s) URL, or a baseUrl or userAgent with a
    character outside its range, is invalid_argument; one final / on baseUrl is dropped.
    """
    if opts.get("timeout", 1) <= 0:
        raise RefError(kind="invalid_argument")
    if not re.fullmatch(r" *[!-~][ -~]*", opts.get("userAgent", "brasil-interface")):
        raise RefError(kind="invalid_argument")
    url: str = opts.get("baseUrl", default)
    if not re.fullmatch(r"[!\"$->@-~]+", url):  # U+0021 to U+007E without # and ?
        raise RefError(kind="invalid_argument")
    try:
        parts = urlsplit(url)
        port = parts.port  # ValueError above 65535
    except ValueError:
        raise RefError(kind="invalid_argument") from None
    if parts.scheme not in ("http", "https") or not parts.hostname or port == 0:
        raise RefError(kind="invalid_argument")
    return url.removesuffix("/")


def get(http: Http, url: str, also: tuple[int, ...] = ()) -> tuple[int, JSON]:
    """GET with C-NET-3 retries. Returns (status, body) for 2xx, 404 and the statuses in `also`.

    Any other status raises its C-ERR-2 kind: `upstream` for a 3xx, which is never followed (C-NET-6).
    """
    status, _, body = http("GET", url)
    for _ in range(MAX_RETRIES):
        if status not in RETRY:
            break
        status, _, body = http("GET", url)
    if OK_FIRST <= status < OK_END or status == NOT_FOUND or status in also:
        return status, body
    if status == RATE_LIMITED:
        raise RefError(kind="rate_limited")
    raise RefError(kind="upstream")


def run(answer_fn: Callable[[Replay], object], case: dict[str, Any], fixture_dir: Path) -> object:
    """Run a network case against its fixture; a harness failure becomes a `harness` error kind with detail."""
    replay = Replay(fixture_dir / f"{case['fixture']}.json")
    try:
        got = answer_fn(replay)
    except RefError as e:
        got = {"error": {"kind": e.kind}}
    problem = replay.leftover()
    return {"error": {"kind": "harness", "detail": problem}} if problem else got
