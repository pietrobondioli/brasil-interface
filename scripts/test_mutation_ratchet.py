"""Tests for mutation_ratchet."""

import json
from pathlib import Path

from mutation_ratchet import compare, main, score


def test_score() -> None:
    assert score({"killed": 8, "total": 10}) == 80.0
    assert score({"killed": 0, "total": 0}) == 0.0


def test_a_run_that_measured_nothing_is_a_drop() -> None:
    nothing = {"killed": 0, "total": 0}
    drops, raises = compare({"ts": 90.2}, {"ts": nothing, "new": nothing})
    assert drops == ["new: 0.0% (baseline 0.0%, 0/0 killed)", "ts: 0.0% (baseline 90.2%, 0/0 killed)"]
    assert raises == []


def test_a_baseline_unit_without_a_result_is_a_drop() -> None:
    drops, _ = compare({"ts": 90.2, "rust": 93.1}, {"ts": {"killed": 9, "total": 10}})
    assert drops == ["rust: no result (baseline 93.1%)"]


def test_compare_drops_and_raises() -> None:
    drops, raises = compare(
        {"ts": 80.0, "rust": 90.0, "go": 70.0},
        {"ts": {"killed": 70, "total": 100}, "rust": {"killed": 90, "total": 100}, "go": {"killed": 80, "total": 100}},
    )
    assert drops == ["ts: 70.0% (baseline 80.0%, 70/100 killed)"]
    assert raises == ["go: 80.0% (baseline 70.0%, 80/100 killed)"]


def test_tolerance_and_new_units() -> None:
    drops, raises = compare({"ts": 80.0}, {"ts": {"killed": 797, "total": 1000}, "new": {"killed": 1, "total": 2}})
    assert drops == []
    assert raises == ["new: 50.0% (baseline 0.0%, 1/2 killed)"]


def test_main_exit_code(tmp_path: Path) -> None:
    (tmp_path / "baseline.json").write_text(json.dumps({"ts": 90.0}))
    (tmp_path / "results").mkdir()
    (tmp_path / "results" / "ts.json").write_text(json.dumps({"killed": 1, "total": 2}))
    assert main([str(tmp_path / "baseline.json"), str(tmp_path / "results")]) == 1
    (tmp_path / "results" / "ts.json").write_text(json.dumps({"killed": 9, "total": 10}))
    assert main([str(tmp_path / "baseline.json"), str(tmp_path / "results")]) == 0
