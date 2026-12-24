# Copyright 2023-2026 Pietro Bondioli
"""Shared fixtures: a local HTTP server that answers with scripted replies, and no live service."""

import contextlib
import threading
from collections.abc import Callable, Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from brasil_interface_apis import http
from brasil_interface_apis.http import Client, Reply
from tests.support import Answer, Recorder, Request


@pytest.fixture
def serve() -> Iterator[Callable[[list[Answer]], tuple[str, Recorder]]]:
    """Return a factory: given replies (the last repeats), it gives a URL and a recorder."""
    servers: list[ThreadingHTTPServer] = []

    def start(answers: list[Answer]) -> tuple[str, Recorder]:
        recorder = Recorder()
        queue = list(answers)

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                recorder.requests.append((self.path, self.headers.get("user-agent", "")))
                recorder.accepts.append(self.headers.get("accept", ""))
                answer = queue.pop(0) if len(queue) > 1 else queue[0]
                if answer.delay:
                    threading.Event().wait(answer.delay)
                payload = answer.body if isinstance(answer.body, bytes) else answer.body.encode()
                # The client of a timeout test hangs up before a delayed reply.
                with contextlib.suppress(ConnectionError):
                    self.send_response(answer.status)
                    for name, value in answer.headers.items():
                        self.send_header(name, value)
                    self.send_header("content-length", str(len(payload)))
                    self.end_headers()
                    self.wfile.write(payload)

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        server.daemon_threads = True
        threading.Thread(target=server.serve_forever, daemon=True).start()
        servers.append(server)
        return f"http://127.0.0.1:{server.server_port}", recorder

    yield start
    for server in servers:
        server.shutdown()
        server.server_close()


@pytest.fixture
def offline(
    monkeypatch: pytest.MonkeyPatch,
) -> Callable[[str], list[Request]]:
    """Answer every request with a 200 and this body, and no connection. Return the requests."""
    requests: list[Request] = []

    def start(body: str) -> list[Request]:
        def send(client: Client, path: str) -> Reply:
            requests.append((client, path))
            return Reply(200, body)

        monkeypatch.setattr(http, "_send", send)
        return requests

    return start


@pytest.fixture
def no_waits(monkeypatch: pytest.MonkeyPatch) -> None:
    """Skip the retry waits, which the conformance cases keep real."""

    def skip(_seconds: float) -> None:
        """Return at once, instead of waiting."""

    monkeypatch.setattr(http.time, "sleep", skip)
