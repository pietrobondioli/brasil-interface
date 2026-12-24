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


def test_five_php_parts_are_summed(tmp_path: Path) -> None:
    for k in range(1, 6):
        write(tmp_path, f"php-{k}of5", k, 10)
    assert join(tmp_path) == []
    assert json.loads((tmp_path / "php.json").read_text()) == {"killed": 15, "total": 50}
    assert [p.name for p in tmp_path.glob("*.json")] == ["php.json"]


def test_twelve_rust_parts_are_summed(tmp_path: Path) -> None:
    for k in range(1, 13):
        write(tmp_path, f"rust-{k}of12", 1, 2)
    assert join(tmp_path) == []
    assert json.loads((tmp_path / "rust.json").read_text()) == {"killed": 12, "total": 24}
    assert [p.name for p in tmp_path.glob("*.json")] == ["rust.json"]


def test_a_missing_php_part_gives_no_result(tmp_path: Path) -> None:
    for k in (1, 2, 4, 5):
        write(tmp_path, f"php-{k}of5", k, 10)
    assert join(tmp_path) == ["php: shards [1, 2, 4, 5] of 5, a shard is missing; no result"]
    assert not (tmp_path / "php.json").exists()
    assert list(tmp_path.glob("*.json")) == []


def test_a_missing_rust_part_gives_no_result_and_keeps_go(tmp_path: Path) -> None:
    for k in range(1, 13):
        if k != 7:
            write(tmp_path, f"rust-{k}of12", 1, 2)
    write(tmp_path, "go-1of2", 1, 2)
    write(tmp_path, "go-2of2", 1, 2)
    problems = join(tmp_path)
    assert problems == ["rust: shards [1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12] of 12, a shard is missing; no result"]
    assert not (tmp_path / "rust.json").exists()
    assert json.loads((tmp_path / "go.json").read_text()) == {"killed": 2, "total": 4}


def test_shards_that_disagree_on_the_part_count_give_no_result(tmp_path: Path) -> None:
    # A unit cut in 2 and in 3 parts at once: the sum of either is wrong, so it has no result.
    write(tmp_path, "rust-1of2", 1, 2)
    write(tmp_path, "rust-2of2", 1, 2)
    for k in (1, 2, 3):
        write(tmp_path, f"rust-{k}of3", 1, 2)
    assert join(tmp_path) == ["rust: shards of [2, 3] parts disagree; no result"]
    assert not (tmp_path / "rust.json").exists()
    assert list(tmp_path.glob("*.json")) == []


def test_a_boolean_count_is_not_a_count(tmp_path: Path) -> None:
    (tmp_path / "rust-1of2.json").write_text('{"killed": true, "total": 10}')
    write(tmp_path, "rust-2of2", 5, 10)
    assert join(tmp_path) == ["rust: a shard is unreadable (TypeError); no result"]
    assert not (tmp_path / "rust.json").exists()


def test_a_shard_with_no_mutant_gives_no_result(tmp_path: Path) -> None:
    write(tmp_path, "rust-1of2", 0, 0)
    write(tmp_path, "rust-2of2", 9, 10)
    assert join(tmp_path) == ["rust: a shard has no mutant; no result"]
    assert not (tmp_path / "rust.json").exists()
