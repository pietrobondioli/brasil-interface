"""The fixture server, over real localhost sockets, and its script entry point."""

import contextlib
import http.client
import json
import runpy
import socketserver
import sys
import threading
from collections.abc import Iterator
from http.server import HTTPServer
from pathlib import Path

import pytest

from tools.replay import server


def write_fixture(folder: Path, name: str, fixture: dict[str, object]) -> None:
    """Write one fixture file into `folder`."""
    (folder / f"{name}.json").write_text(json.dumps(fixture), encoding="utf-8")


@pytest.fixture
def fixtures(tmp_path: Path) -> Path:
    """Return a folder with a JSON fixture and a text fixture."""
    write_fixture(tmp_path, "json", {"path": "/api/a", "status": 200, "headers": {}, "body": [{"id": 1}]})
    write_fixture(
        tmp_path,
        "text",
        {
            "path": "/api/b",
            "status": 503,
            "headers": {"content-type": "text/plain", "retry-after": "7"},
            "body": "busy",
        },
    )
    return tmp_path


@pytest.fixture
def running(fixtures: Path) -> Iterator[int]:
    """Serve the fixtures on a free localhost port for one test."""
    httpd = HTTPServer(("127.0.0.1", 0), server.make_handler(server.load(str(fixtures))))
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield httpd.server_address[1]
    finally:
        httpd.shutdown()
        httpd.server_close()


def get(port: int, path: str) -> tuple[int, dict[str, str], bytes]:
    """GET a path from the local server; return the status, the headers and the body."""
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        conn.request("GET", path)
        reply = conn.getresponse()
        return reply.status, dict(reply.getheaders()), reply.read()
    finally:
        conn.close()


def test_load_keys_fixtures_by_path(fixtures: Path) -> None:
    """Each fixture is found by its path."""
    routes = server.load(str(fixtures))
    assert sorted(routes) == ["/api/a", "/api/b"]
    assert routes["/api/b"]["status"] == 503


def test_load_refuses_a_duplicate_path(tmp_path: Path) -> None:
    """Two fixtures for one path stop the server with the path named."""
    write_fixture(tmp_path, "one", {"path": "/p", "status": 200, "headers": {}, "body": ""})
    write_fixture(tmp_path, "two", {"path": "/p", "status": 200, "headers": {}, "body": ""})
    with pytest.raises(SystemExit, match="duplicate fixture path /p"):
        server.load(str(tmp_path))


def test_serves_json_text_and_404(running: int, capsys: pytest.CaptureFixture[str]) -> None:
    """A JSON body is sent as JSON, a text body with its own headers, and an unknown path as the live 404."""
    status, headers, body = get(running, "/api/a?x=1")
    assert (status, headers["content-type"], json.loads(body)) == (200, "application/json; charset=utf-8", [{"id": 1}])
    assert headers["content-length"] == str(len(body))

    status, headers, body = get(running, "/api/b")
    assert (status, body) == (503, b"busy")
    assert headers["content-type"] == "text/plain"
    assert headers["retry-after"] == "7"

    status, headers, body = get(running, "/nothing")
    assert (status, body) == (404, b"")
    assert headers["content-type"] == "text/plain; charset=utf-8"
    assert capsys.readouterr().err == ""


def test_script_entry_point_prints_the_port(
    fixtures: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Run as a script, the server prints LISTENING with its port and stops cleanly on Ctrl-C."""
    monkeypatch.delitem(sys.modules, "tools.replay.server")  # run it fresh, as python -m would

    def interrupted(_self: socketserver.BaseServer, _poll_interval: float = 0.5) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(socketserver.BaseServer, "serve_forever", interrupted)
    monkeypatch.setattr(sys, "argv", ["server.py", "--fixtures", str(fixtures), "--port", "0"])
    with contextlib.suppress(SystemExit):
        runpy.run_module("tools.replay.server", run_name="__main__")
    assert capsys.readouterr().out.startswith("LISTENING ")
