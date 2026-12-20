#!/usr/bin/env python3
"""Serve recorded API fixtures by request path on localhost. Stdlib only.

Usage: python3 -I tools/replay/server.py --fixtures DIR [--port N]

Each DIR/*.json has "path", "status", "headers" and "body". A string body is sent as text,
any other body as JSON. Port 0 picks a free port. The server prints "LISTENING <port>" on
stdout once it is ready. Unknown paths get the live API's 404 shape (empty body).
"""

import argparse
import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlsplit


def load(directory):
    routes = {}
    for file in sorted(Path(directory).glob("*.json")):
        fixture = json.loads(file.read_text(encoding="utf-8"))
        if fixture["path"] in routes:
            raise SystemExit(f"duplicate fixture path {fixture['path']} in {file}")
        routes[fixture["path"]] = fixture
    return routes


def make_handler(routes):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            fixture = routes.get(urlsplit(self.path).path)
            if fixture is None:
                status, headers, body = 404, {}, ""
            else:
                status, headers, body = fixture["status"], dict(fixture["headers"]), fixture["body"]
            if isinstance(body, str):
                payload = body.encode("utf-8")
                headers.setdefault("content-type", "text/plain; charset=utf-8")
            else:
                payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
                headers.setdefault("content-type", "application/json; charset=utf-8")
            self.send_response(status)
            for name, value in headers.items():
                self.send_header(name, value)
            self.send_header("content-length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, format, *args):
            pass

    return Handler


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixtures", required=True)
    parser.add_argument("--port", type=int, default=0)
    args = parser.parse_args()
    server = HTTPServer(("127.0.0.1", args.port), make_handler(load(args.fixtures)))
    print(f"LISTENING {server.server_address[1]}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    sys.exit(main())
