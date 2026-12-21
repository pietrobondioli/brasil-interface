"""Tests for ci_plan."""

from pathlib import Path

from ci_plan import all_units, plan, unit_dir, with_target

UNITS = {"ts": "packages/ts", "rust": "packages/rust", "lean": "proofs", "go": "packages/go/brasilinterface"}


def test_package_change_runs_only_that_unit() -> None:
    assert plan(["packages/ts/src/cpf.ts"], UNITS)["units"] == [{"unit": "ts", "dir": "packages/ts"}]


def test_spec_change_runs_everything() -> None:
    p = plan(["spec/domains/cpf/rules.en.md"], UNITS)
    assert [u["unit"] for u in p["units"]] == ["go", "lean", "rust", "ts"]
    assert p["spec"] is True


def test_prefix_is_a_directory() -> None:
    assert plan(["packages/tsx/a"], UNITS)["units"] == []


def test_lean_and_go_dirs() -> None:
    assert plan(["proofs/Brasil/Cpf.lean"], UNITS)["units"] == [{"unit": "lean", "dir": "proofs"}]
    assert plan(["packages/go/brasilinterface/cpf/cpf.go"], UNITS)["units"] == [
        {"unit": "go", "dir": "packages/go/brasilinterface"},
    ]


def test_the_go_module_of_the_network_clients_belongs_to_go() -> None:
    assert [u["unit"] for u in plan(["packages/go/brasilinterface-apis/ibge/ibge.go"], UNITS)["units"]] == ["go"]


def test_unit_dir() -> None:
    assert unit_dir("ts") == "packages/ts"
    assert unit_dir("go") == "packages/go/brasilinterface"
    assert unit_dir("lean") == "proofs"


def test_all_units_discovers_packages_and_special_dirs(tmp_path: Path) -> None:
    for d in ["packages/ts", "packages/go/brasilinterface", "proofs", "packages/empty"]:
        (tmp_path / d).mkdir(parents=True)
    for d in ["packages/ts", "packages/go/brasilinterface", "proofs"]:
        (tmp_path / d / "Makefile").write_text("ci:\n")
    assert all_units(tmp_path) == {"ts": "packages/ts", "go": "packages/go/brasilinterface", "lean": "proofs"}


def test_with_target(tmp_path: Path) -> None:
    for d, text in [("packages/ts", "ci:\nmutation: ## x\n"), ("packages/rust", "ci:\n")]:
        (tmp_path / d).mkdir(parents=True)
        (tmp_path / d / "Makefile").write_text(text)
    assert with_target("mutation", tmp_path) == [{"unit": "ts", "dir": "packages/ts"}]
