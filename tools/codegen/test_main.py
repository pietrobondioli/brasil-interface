"""Tests for the entry point: writing files, removing stale ones, and failing backends."""

import subprocess
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

import pytest

from tools.codegen import main, model


def fake_backend(render: Callable[[list[model.Domain]], dict[str, str]]) -> ModuleType:
    """Return a module with a render function, as a backend is."""
    mod = ModuleType("fake_backend")
    mod.__dict__["render"] = render
    return mod


def no_domains() -> list[model.Domain]:
    """Return an empty model, so main writes no cases."""
    return []


def test_write_replaces_only_changed_text(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(main, "WRITTEN", set[Path]())
    target = tmp_path / "sub" / "out.txt"
    main.write(target, "one")
    main.write(target, "one")
    assert target.read_text() == "one"
    main.write(target, "two")
    assert target.read_text() == "two"
    assert {target.resolve()} == main.WRITTEN


def test_remove_stale_deletes_only_files_no_backend_wrote(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    kept = tmp_path / "kept.txt"
    stale = tmp_path / "stale.txt"
    kept.write_text("x")
    stale.write_text("x")
    monkeypatch.setattr(main, "WRITTEN", {kept.resolve()})
    monkeypatch.setattr(model, "ROOT", tmp_path)

    def grep(cmd: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(cmd, 0, stdout="kept.txt\nstale.txt\n", stderr="")

    monkeypatch.setattr(main.subprocess, "run", grep)
    main.remove_stale()
    assert kept.exists()
    assert not stale.exists()


def test_main_reports_a_failing_backend_and_writes_the_rest(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    langs = tmp_path / "langs"
    langs.mkdir()
    for name in ("bad", "good", "_skip"):
        (langs / f"{name}.py").write_text("")

    def broken(_domains: list[model.Domain]) -> dict[str, str]:
        msg = "boom"
        raise ValueError(msg)

    def good(_domains: list[model.Domain]) -> dict[str, str]:
        return {"out/good.txt": "ok\n"}

    fakes = {"tools.codegen.langs.bad": fake_backend(broken), "tools.codegen.langs.good": fake_backend(good)}

    def fake_import(name: str) -> ModuleType:
        return fakes[name]

    monkeypatch.setattr(main, "HERE", tmp_path)
    monkeypatch.setattr(model, "ROOT", tmp_path)
    monkeypatch.setattr(model, "load", no_domains)
    monkeypatch.setattr(main.importlib, "import_module", fake_import)
    with pytest.raises(SystemExit, match="bad: boom"):
        main.main()
    assert (tmp_path / "out/good.txt").read_text() == "ok\n"
