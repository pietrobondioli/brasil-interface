"""The replay server, over real localhost sockets, and its script entry point."""

import http.client
import io
import json
import runpy
import sys
import time
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tools.replay import server

API = "https://api.example.com"


def exchange(path: str, response: server.Response) -> server.Exchange:
    """Return one recorded GET and its reply."""
    return {"request": {"method": "GET", "url": API + path}, "response": response}


@pytest.fixture
def running(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[server.Server]:
    """Serve one spec fixture and the extra ones of a domain `demo`, on a free localhost port."""
    spec, extra = tmp_path / "spec/domains/demo/fixtures", tmp_path / "tools/replay/cases"
    spec.mkdir(parents=True)
    extra.mkdir(parents=True)
    two = [
        exchange("/a?x=1%2F2", {"status": 200, "headers": {"x-kind": "json"}, "body": [{"name": "Pará"}]}),
        exchange("/b", {"status": 503, "body": "busy"}),
    ]
    (spec / "two.json").write_text(json.dumps(two), encoding="utf-8")
    fixtures = {
        "closed": [exchange("/a", {"close": True})],
        "later": [
            exchange("/a", {"status": 429, "headers": {"retry-after": f"{form}+30"}}) for form in server.DATE_FORMATS
        ],
        "plus": [exchange("/a", {"status": 429, "headers": {"retry-after": "+30"}})],
        "raw": [exchange("/a", {"status": 200, "raw": {"head": "5b22ff22", "fill": "20", "count": 3, "tail": "5d"}})],
    }
    (extra / "demo.json").write_text(json.dumps({"fixtures": fixtures}), encoding="utf-8")
    monkeypatch.setattr(server, "ROOT", tmp_path)
    httpd = server.start()
    yield httpd
    httpd.shutdown()
    httpd.server_close()


def get(httpd: server.Server, path: str) -> tuple[int, dict[str, str], str]:
    """GET a path from the server; return the status, the headers and the body."""
    conn = http.client.HTTPConnection("127.0.0.1", httpd.server_port, timeout=5)
    try:
        conn.request("GET", path)
        reply = conn.getresponse()
        return reply.status, dict(reply.getheaders()), reply.read().decode()
    finally:
        conn.close()


def test_the_recorded_requests_get_their_replies_and_an_empty_verdict(
    running: server.Server, capsys: pytest.CaptureFixture[str]
) -> None:
    """A JSON body is sent as JSON and a text body as is. The server logs nothing."""
    status, headers, body = get(running, "/s1/demo/two/a?x=1/2")
    assert (status, headers["x-kind"], json.loads(body)) == (200, "json", [{"name": "Pará"}])
    assert get(running, "/s1/demo/two/b")[::2] == (503, "busy")
    assert get(running, "/_check/s1/demo/two")[::2] == (200, "")
    assert capsys.readouterr().err == ""


def test_the_verdict_names_a_missing_a_different_and_an_extra_request(running: server.Server) -> None:
    """Each session has its own replay. The first thing that goes wrong is the one reported."""
    get(running, "/s1/demo/two/a?x=1/2")
    assert get(running, "/_check/s1/demo/two")[2] == "1 fixture exchange(s) not requested"
    assert get(running, "/s2/demo/two/b")[0] == 599
    get(running, "/s2/demo/two/c")
    assert get(running, "/_check/s2/demo/two")[2] == "request GET /b, fixture has GET /a?x=1/2"
    get(running, "/s3/demo/two/a?x=1/2")
    get(running, "/s3/demo/two/b")
    assert get(running, "/s3/demo/two/b")[0] == 599
    assert running.finish("s3/demo/two") == "request GET /b past the end of the fixture"


def test_an_extra_fixture_can_drop_the_connection_or_send_a_date_from_now(running: server.Server) -> None:
    """The two reply forms the spec fixtures do not have."""
    with pytest.raises(http.client.RemoteDisconnected):
        get(running, "/s1/demo/closed/a")
    for form in server.DATE_FORMATS.values():
        status, headers, _ = get(running, "/s1/demo/later/a")
        sent = datetime.strptime(headers["retry-after"], form).replace(tzinfo=UTC)
        assert (status, 27 < sent.timestamp() - time.time() <= 30) == (429, True)
    assert get(running, "/s1/demo/plus/a")[1]["retry-after"] == "+30"


def test_a_raw_reply_sends_its_bytes_as_they_are(running: server.Server) -> None:
    """Bytes a text body cannot carry, such as invalid UTF-8, go out unchanged with their own length."""
    conn = http.client.HTTPConnection("127.0.0.1", running.server_port, timeout=5)
    try:
        conn.request("GET", "/s1/demo/raw/a")
        reply = conn.getresponse()
        assert (reply.getheader("content-length"), reply.read()) == ("8", b'["\xff"   ]')
    finally:
        conn.close()


def test_a_request_the_handler_cannot_route_prints_no_traceback(
    running: server.Server, capsys: pytest.CaptureFixture[str]
) -> None:
    """The handler thread fails quietly, as it does when a client hangs up."""
    with pytest.raises(http.client.RemoteDisconnected):
        get(running, "/nowhere")
    assert capsys.readouterr().err == ""


def test_script_entry_point_prints_the_port(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Run as a script, the server prints LISTENING with its port and stops when stdin closes."""
    monkeypatch.setattr(sys, "stdin", io.StringIO())
    runpy.run_path(server.__file__, run_name="__main__")
    assert capsys.readouterr().out.startswith("LISTENING ")
