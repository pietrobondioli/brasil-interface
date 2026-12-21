"""Fixture replay for network cases (contract-format: network functions, DEC-82). CI never calls the network.

A fixture is a list of {request, response} in call order. The replay serves the responses and records a
harness failure when a request differs, comes past the end of the list, or the list is not used up.
An empty list means the call must raise before any request.
"""
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from norm import Err

RETRY = {502, 503, 504}  # C-NET-3: at most 2 retries, on these statuses (and network, timeout)


class Replay:
    def __init__(self, path):
        self.exchanges = json.loads(Path(path).read_text())
        self.used = 0
        self.failure = None

    def __call__(self, method, url):
        if self.used >= len(self.exchanges):
            self.failure = f"request {method} {url} past the end of the fixture"
            raise Err("harness")
        want = self.exchanges[self.used]["request"]
        if (want["method"], want["url"]) != (method, url):
            self.failure = f"request {method} {url}, fixture has {want['method']} {want['url']}"
            raise Err("harness")
        self.used += 1
        r = self.exchanges[self.used - 1]["response"]
        return r["status"], r.get("headers", {}), r.get("body")

    def leftover(self):
        if self.failure:
            return self.failure
        if self.used != len(self.exchanges):
            return f"{len(self.exchanges) - self.used} fixture exchange(s) not requested"
        return None


def base_url(opts, default):
    """C-NET-2: a timeout of 0 or less, a baseUrl that is not an absolute http(s) URL, or a baseUrl or userAgent with a character
    outside its range, is invalid_argument; one final / on baseUrl is dropped."""
    if opts.get("timeout", 1) <= 0:
        raise Err("invalid_argument")
    if not re.fullmatch(r" *[!-~][ -~]*", opts.get("userAgent", "brasil-interface")):
        raise Err("invalid_argument")
    url = opts.get("baseUrl", default)
    if not re.fullmatch(r"[!\"$->@-~]+", url):  # U+0021 to U+007E without # and ?
        raise Err("invalid_argument")
    try:
        parts = urlsplit(url)
        port = parts.port  # ValueError above 65535
    except ValueError:
        raise Err("invalid_argument") from None
    if parts.scheme not in ("http", "https") or not parts.hostname or port == 0:
        raise Err("invalid_argument")
    return url.removesuffix("/")


def get(http, url):
    """GET with C-NET-3 retries. Returns (status, body) for 2xx and 404; raises the C-ERR-2 kind otherwise,
    `upstream` for a 3xx, which is never followed (C-NET-6)."""
    for attempt in range(3):
        status, _, body = http("GET", url)
        if status in RETRY and attempt < 2:
            continue
        break
    if 200 <= status < 300 or status == 404:
        return status, body
    if status == 429:
        raise Err("rate_limited")
    raise Err("upstream")


def run(answer_fn, case, fixture_dir):
    """Run a network case against its fixture; a harness failure becomes a `harness` error kind with detail."""
    replay = Replay(fixture_dir / f"{case['fixture']}.json")
    try:
        got = answer_fn(replay)
    except Err as e:
        got = {"error": {"kind": e.kind}}
    problem = replay.leftover()
    return {"error": {"kind": "harness", "detail": problem}} if problem else got
