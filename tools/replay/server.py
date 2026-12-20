"""Serve recorded API fixtures by request path on localhost. Stdlib only.

Usage: python3 -I tools/replay/server.py --fixtures DIR [--port N]

Each DIR/*.json has "path", "status", "headers" and "body". A string body is sent as text,
any other body as JSON. Port 0 picks a free port. The server prints "LISTENING <port>" on
stdout once it is ready. Unknown paths get the live API's 404 shape (empty body).
"""

import argparse
import contextlib
import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import TypedDict
from urllib.parse import urlsplit


class Fixture(TypedDict):
    """One recorded response: the request path, the status, the headers and the body."""

    path: str
    status: int
    headers: dict[str, str]
    body: object


NOT_FOUND: Fixture = {"path": "", "status": 404, "headers": {}, "body": ""}


def load(directory: str) -> dict[str, Fixture]:
    """Read every fixture file in `directory`, keyed by request path. A duplicate path exits."""
    routes: dict[str, Fixture] = {}
    for file in sorted(Path(directory).glob("*.json")):
        fixture: Fixture = json.loads(file.read_text(encoding="utf-8"))
        if fixture["path"] in routes:
            sys.exit(f"duplicate fixture path {fixture['path']} in {file}")
        routes[fixture["path"]] = fixture
    return routes


def make_handler(routes: dict[str, Fixture]) -> type[BaseHTTPRequestHandler]:
    """Return a request handler class that answers from `routes`."""

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            """Answer with the fixture for the request path, or with the live API's 404."""
            fixture = routes.get(urlsplit(self.path).path, NOT_FOUND)
            headers = dict(fixture["headers"])
            body = fixture["body"]
            if isinstance(body, str):
                payload = body.encode("utf-8")
                headers.setdefault("content-type", "text/plain; charset=utf-8")
            else:
                payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
                headers.setdefault("content-type", "application/json; charset=utf-8")
            self.send_response(fixture["status"])
            for name, value in headers.items():
                self.send_header(name, value)
            self.send_header("content-length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, *args: object, **kwargs: object) -> None:
            """Stay quiet: the server writes nothing per request."""

    return Handler


def main() -> None:
    """Parse the arguments, then serve the fixtures on 127.0.0.1 until interrupted."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixtures", required=True)
    parser.add_argument("--port", type=int, default=0)
    args = parser.parse_args()
    server = HTTPServer(("127.0.0.1", args.port), make_handler(load(args.fixtures)))
    sys.stdout.write(f"LISTENING {server.server_address[1]}\n")
    sys.stdout.flush()
    with contextlib.suppress(KeyboardInterrupt):
        server.serve_forever()


if __name__ == "__main__":
    main()
