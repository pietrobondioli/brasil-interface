# Copyright 2023-2026 Pietro Bondioli
"""The ruff per-file ignores name only files that exist: a removed area leaves no stale line."""

import tomllib
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1]


def test_every_per_file_ignore_names_a_file_that_exists() -> None:
    """Each src/ key of the per-file ignores is a file of the package."""
    config = tomllib.loads((PACKAGE / "pyproject.toml").read_text(encoding="utf-8"))
    keys = [k for k in config["tool"]["ruff"]["lint"]["per-file-ignores"] if k.startswith("src/")]
    assert keys
    assert [k for k in keys if not (PACKAGE / k).is_file()] == []
