"""Replay recorded API exchanges on localhost, and say whether a client made exactly the recorded requests.

Usage: python3 -I tools/replay/server.py     prints "LISTENING <port>", then serves until its stdin closes

A case with a `fixture` runs with the option baseUrl = http://127.0.0.1:<port>/<session>/<domain>/<fixture>.
<session> is any path-safe name, the case id for example, so parallel tests never share a replay. After the
call, GET /_check/<session>/<domain>/<fixture> answers with an empty body when every recorded request was
made, in order and nothing else, or with what went wrong (contract-format, network functions).

Fixtures are spec/domains/<domain>/fixtures/<name>.json, and the `fixtures` of tools/replay/cases/<domain>.json:
error replies no recording shows. Those also use two forms the spec fixtures do not have:
- response {"close": true} drops the connection with no reply; {"delay": 2, ...} replies after 2 seconds;
- response {"raw": {"head": hex, "fill": hex, "count": n, "tail": hex}} sends bytes no text body can carry
  (invalid UTF-8) or a body over 10 MiB: the head, n copies of the fill byte, then the tail;
- the header value "http-date+30" becomes the HTTP date 30 seconds from now, "rfc850-date+30" and "asctime-date+30"
  the same date in the two old formats of RFC 9110.

Stdlib only and no `tools.` import: other languages' tests run this file as a script.
"""

import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import NotRequired, TypedDict, cast
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
DATE_FORMATS = {
    "http-date": "%a, %d %b %Y %H:%M:%S GMT",
    "rfc850-date": "%A, %d-%b-%y %H:%M:%S GMT",
    "asctime-date": "%a %b %e %H:%M:%S %Y",
}


class RawBody(TypedDict):
    """Bytes a text body cannot carry: hex `head`, then `count` copies of hex `fill`, then hex `tail`."""

    head: NotRequired[str]
    fill: NotRequired[str]
    count: NotRequired[int]
    tail: NotRequired[str]


class Response(TypedDict):
    """One reply."""

    status: NotRequired[int]
    headers: NotRequired[dict[str, str]]
    body: NotRequired[object]
    raw: NotRequired[RawBody]
    close: NotRequired[bool]
    delay: NotRequired[float]


def raw_bytes(raw: RawBody) -> bytes:
    """Return a raw body: the head, `count` copies of the fill, then the tail."""
    head = bytes.fromhex(raw.get("head", ""))
    fill = bytes.fromhex(raw.get("fill", ""))
    tail = bytes.fromhex(raw.get("tail", ""))
    return head + fill * raw.get("count", 0) + tail


class Exchange(TypedDict):
    """One recorded request and its reply."""

    request: dict[str, str]
    response: Response


def load(domain: str, name: str) -> list[Exchange]:
    """Return the exchanges of a fixture, from the spec or else from the extra cases."""
    path = ROOT / "spec/domains" / domain / "fixtures" / f"{name}.json"
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    extra = json.loads((ROOT / "tools/replay/cases" / f"{domain}.json").read_text(encoding="utf-8"))
    return extra["fixtures"][name]


def header_value(value: str) -> str:
    """Return a recorded header value, with `<format>+<seconds>` made a date that long from now."""
    name, plus, seconds = value.partition("+")
    if not plus or name not in DATE_FORMATS:
        return value
    return time.strftime(DATE_FORMATS[name], time.gmtime(time.time() + int(seconds)))


def target(url: str) -> str:
    """Return the path and query of a URL, percent-decoded, so `/` and `%2F` in a query compare equal."""
    parts = urlsplit(url)
    return unquote(f"{parts.path}?{parts.query}" if parts.query else parts.path)


class Replay:
    """One fixture being replayed to one call."""

    def __init__(self, exchanges: list[Exchange]) -> None:
        """Start at the first exchange."""
        self.exchanges = exchanges
        self.used = 0
        self.failure = ""

    def answer(self, method: str, path: str) -> Response:
        """Return the reply to a request. One that differs from the recording gets a 599 and fails the check."""
        got = f"{method} {unquote(path)}"
        if self.used == len(self.exchanges):
            self.failure = self.failure or f"request {got} past the end of the fixture"
            return {"status": 599, "body": self.failure}
        exchange = self.exchanges[self.used]
        want = f"{exchange['request']['method']} {target(exchange['request']['url'])}"
        if got != want:
            self.failure = self.failure or f"request {got}, fixture has {want}"
            return {"status": 599, "body": self.failure}
        self.used += 1
        return exchange["response"]

    def verdict(self) -> str:
        """Return what went wrong, or an empty string."""
        left = len(self.exchanges) - self.used
        return self.failure or (f"{left} fixture exchange(s) not requested" if left else "")


class Handler(BaseHTTPRequestHandler):
    """Routes a request to the replay its first three path segments name."""

    def do_GET(self) -> None:
        """Answer from the replay, or with the verdict of `/_check/...`, which also ends that replay."""
        server = cast("Server", self.server)
        if self.path.startswith("/_check/"):
            key = self.path.removeprefix("/_check/")
            self.reply({"status": 200, "body": server.finish(key)})
            return
        session, domain, name, rest = self.path.lstrip("/").split("/", 3)
        self.reply(server.answer(f"{session}/{domain}/{name}", f"/{rest}"))

    def reply(self, response: Response) -> None:
        """Send one reply. A string body is text, any other body is JSON."""
        if response.get("close"):
            self.close_connection = True
            return
        time.sleep(response.get("delay", 0))
        if "raw" in response:
            payload = raw_bytes(response["raw"])
        else:
            body = response.get("body", "")
            text = body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)
            payload = text.encode("utf-8")
        self.send_response(response.get("status", 200))
        for name, value in response.get("headers", {}).items():
            self.send_header(name, header_value(value))
        self.send_header("content-length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *args: object, **kwargs: object) -> None:
        """Stay quiet: the server writes nothing per request."""


class Server(ThreadingHTTPServer):
    """The replay server: one thread per connection, one Replay per session and fixture."""

    daemon_threads = True
    # Tests run a whole case file at once. The default of 5 waiting connections drops some of them.
    request_queue_size = 512

    def __init__(self) -> None:
        """Listen on a free port of 127.0.0.1."""
        super().__init__(("127.0.0.1", 0), Handler)
        self.replays: dict[str, Replay] = {}
        self.lock = threading.Lock()

    @property
    def url(self) -> str:
        """Return the root URL of the server."""
        return f"http://127.0.0.1:{self.server_port}"

    def replay(self, key: str) -> Replay:
        """Return the replay of `<session>/<domain>/<fixture>`, started on its first use."""
        if key not in self.replays:
            _, domain, name = key.split("/")
            self.replays[key] = Replay(load(domain, name))
        return self.replays[key]

    def answer(self, key: str, path: str) -> Response:
        """Answer one client request."""
        with self.lock:
            return self.replay(key).answer("GET", path)

    def finish(self, key: str) -> str:
        """End a replay and return its verdict."""
        with self.lock:
            verdict = self.replay(key).verdict()
            del self.replays[key]
            return verdict

    def handle_error(self, request: object, client_address: object) -> None:
        """Ignore a client that hung up: the timeout cases do that on purpose."""
        _ = request, client_address


def start() -> Server:
    """Serve on a background thread and return the server."""
    server = Server()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def main() -> None:
    """Serve until stdin closes, which happens when the test that started this exits."""
    server = start()
    sys.stdout.write(f"LISTENING {server.server_port}\n")
    sys.stdout.flush()
    sys.stdin.read()
    server.shutdown()


if __name__ == "__main__":
    main()
