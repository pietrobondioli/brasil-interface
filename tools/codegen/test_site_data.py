"""Tests for the docs site data: built before the site, never written by make generate."""

from pathlib import Path

import pytest

from tools.codegen import main, model, site_data
from tools.codegen.langs import docs

FILES = ["catalog.json", "cli-mcp.json", "sources.json", "stats.json"]


def test_run_writes_every_site_data_file(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[Path] = []

    def record(path: Path, _text: str) -> None:
        seen.append(path)

    monkeypatch.setattr(main, "write", record)
    site_data.run()
    assert sorted(p.name for p in seen) == FILES
    assert all(p.parent == model.ROOT / docs.DATA_DIR for p in seen)


def test_make_generate_leaves_the_site_data_out() -> None:
    assert not [f for f in docs.render(model.load()) if f.startswith(docs.DATA_DIR)]
