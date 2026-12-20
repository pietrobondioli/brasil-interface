"""Recording: the request it makes, the status it refuses, and the fixtures it writes. Never the network."""

import io
import json
import runpy
import sys
import urllib.error
import urllib.request
from collections.abc import Callable
from email.message import Message
from pathlib import Path
from typing import Self

import pytest

from tools.replay import record


class FakeReply:
    """A stand-in for the reply urlopen gives: a status, headers and a body."""

    def __init__(self, status: int, content_type: str, body: bytes) -> None:
        """Keep the status, the content type and the body."""
        self.status = status
        self.headers = {"Content-Type": content_type}
        self._body = body

    def read(self) -> bytes:
        """Return the body."""
        return self._body

    def __enter__(self) -> Self:
        """Enter the context, as urlopen's reply does."""
        return self

    def __exit__(self, *exc: object) -> None:
        """Leave the context; there is nothing to close."""


def fake_urlopen(reply: FakeReply, seen: list[urllib.request.Request]) -> Callable[..., FakeReply]:
    """Return a urlopen stand-in that records each request and answers with `reply`."""

    def urlopen(request: urllib.request.Request, **_options: object) -> FakeReply:
        seen.append(request)
        return reply

    return urlopen


def test_fetch_parses_json_and_sends_the_agent(monkeypatch: pytest.MonkeyPatch) -> None:
    """A JSON reply is parsed; the request goes to https with the User-Agent set."""
    seen: list[urllib.request.Request] = []
    reply = FakeReply(200, "application/json; charset=utf-8", b'[{"id": 1}]')
    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen(reply, seen))
    status, content_type, body = record.fetch("/api/v1/localidades/estados")
    assert (status, content_type, body) == (200, "application/json; charset=utf-8", [{"id": 1}])
    assert seen[0].full_url == "https://servicodados.ibge.gov.br/api/v1/localidades/estados"
    assert seen[0].get_header("User-agent") == record.USER_AGENT


def test_fetch_keeps_text_bodies(monkeypatch: pytest.MonkeyPatch) -> None:
    """A non-JSON reply is kept as text."""
    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen(FakeReply(200, "text/plain", b"ok"), []))
    assert record.fetch("/x") == (200, "text/plain", "ok")


def test_fetch_returns_error_replies(monkeypatch: pytest.MonkeyPatch) -> None:
    """An HTTP error is returned as a status, not raised."""

    def refuse(request: urllib.request.Request, **_options: object) -> None:
        headers = Message()
        headers["Content-Type"] = "application/json"
        raise urllib.error.HTTPError(request.full_url, 503, "busy", headers, io.BytesIO(b'{"e": 1}'))

    monkeypatch.setattr(urllib.request, "urlopen", refuse)
    assert record.fetch("/x") == (503, "application/json", {"e": 1})


def test_write_creates_the_folder_and_the_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A fixture is written as indented JSON with a final newline, in a folder made on demand."""
    out = tmp_path / "fixtures"
    monkeypatch.setattr(record, "OUT", out)
    record.write("x", {"a": "é"})
    assert (out / "x.json").read_text(encoding="utf-8") == '{\n  "a": "é"\n}\n'


def test_main_writes_every_fixture(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """With every live status 200, main writes the five recorded and the four synthetic fixtures."""
    out = tmp_path / "fixtures"
    monkeypatch.setattr(record, "OUT", out)

    def fetch_ok(_path: str) -> tuple[int, str, object]:
        return 200, "application/json", []

    monkeypatch.setattr(record, "fetch", fetch_ok)
    record.main()
    assert len(list(out.glob("*.json"))) == len(record.RECORDED) + len(record.SYNTHETIC)
    recorded = json.loads((out / "estados.json").read_text(encoding="utf-8"))
    assert recorded["path"] == "/api/v1/localidades/estados"
    assert recorded["source"] == "recorded"
    assert recorded["from"] == record.BASE
    assert json.loads((out / "estados_MG_municipios_500.json").read_text(encoding="utf-8"))["status"] == 500
    assert "wrote synthetic municipios_1100015_404" in capsys.readouterr().out


def test_main_stops_on_a_live_status_other_than_200(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A live answer that is not 200 stops the recording with the path and the status."""

    def fetch_500(_path: str) -> tuple[int, str, object]:
        return 500, "text/plain", "boom"

    monkeypatch.setattr(record, "OUT", tmp_path / "fixtures")
    monkeypatch.setattr(record, "fetch", fetch_500)
    with pytest.raises(SystemExit, match="expected 200, got 500"):
        record.main()


def test_module_runs_as_a_script(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """Run as a script, the module records, with the network and the disk writes stubbed out."""
    monkeypatch.delitem(sys.modules, "tools.replay.record")  # run it fresh, as python -m would

    def no_mkdir(_self: Path, **_options: object) -> None:
        return None

    def no_write(_self: Path, text: str, **_options: object) -> int:
        return len(text)

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen(FakeReply(200, "application/json", b"[]"), []))
    monkeypatch.setattr(Path, "mkdir", no_mkdir)
    monkeypatch.setattr(Path, "write_text", no_write)
    runpy.run_module("tools.replay.record", run_name="__main__")
    assert "recorded estados: /api/v1/localidades/estados -> 200" in capsys.readouterr().out
