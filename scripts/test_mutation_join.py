"""Tests for mutation_join."""

import json
from pathlib import Path

from mutation_join import join


def write(results: Path, name: str, killed: int, total: int) -> None:
    (results / f"{name}.json").write_text(json.dumps({"killed": killed, "total": total}))


def test_all_shards_are_summed_and_removed(tmp_path: Path) -> None:
    write(tmp_path, "rust-1of2", 8, 10)
    write(tmp_path, "rust-2of2", 1, 2)
    write(tmp_path, "go", 5, 6)
    join(tmp_path)
    assert json.loads((tmp_path / "rust.json").read_text()) == {"killed": 9, "total": 12}
    assert json.loads((tmp_path / "go.json").read_text()) == {"killed": 5, "total": 6}
    assert sorted(p.name for p in tmp_path.glob("*.json")) == ["go.json", "rust.json"]


def test_a_missing_shard_gives_no_result(tmp_path: Path) -> None:
    write(tmp_path, "rust-1of4", 8, 10)
    write(tmp_path, "rust-3of4", 8, 10)
    write(tmp_path, "rust-4of4", 8, 10)
    join(tmp_path)
    assert not (tmp_path / "rust.json").exists()
    assert list(tmp_path.glob("*.json")) == []


def test_no_shard_gives_no_result(tmp_path: Path) -> None:
    join(tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_an_unreadable_shard_gives_no_result_and_a_reason(tmp_path: Path) -> None:
    write(tmp_path, "rust-1of2", 8, 10)
    (tmp_path / "rust-2of2.json").write_text("{not json")
    problems = join(tmp_path)
    assert not (tmp_path / "rust.json").exists()
    assert problems == ["rust: a shard is unreadable (JSONDecodeError); no result"]
    assert list(tmp_path.glob("*.json")) == []


def test_a_missing_shard_gives_a_reason(tmp_path: Path) -> None:
    write(tmp_path, "rust-1of2", 8, 10)
    assert join(tmp_path) == ["rust: shards [1] of 2, a shard is missing; no result"]
