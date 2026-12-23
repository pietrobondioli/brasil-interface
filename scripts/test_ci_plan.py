"""Tests for ci_plan."""

import subprocess
from pathlib import Path

import pytest
from ci_plan import GLOBAL, ROOT, all_units, changed, no_unit, own_folders, plan, touched, unit_dir, with_target

UNITS = {"ts": "packages/ts", "rust": "packages/rust", "lean": "proofs", "go": "packages/go/brasilinterface"}


def test_package_change_runs_only_that_unit() -> None:
    assert plan(["packages/ts/src/cpf.ts"], UNITS)["units"] == [{"unit": "ts", "dir": "packages/ts"}]


@pytest.mark.parametrize(
    "path",
    [
        "spec/domains/cpf/contract.json",
        "spec/cases/cpf.json",
        "spec/data/cbo.json",
        "spec/data/cbo.NOTICE.md",
        "spec/schema/cases.schema.json",
        "spec/catalog/catalog.json",
        "spec/conventions/naming.json",
        "spec/conventions/conventions.md",
        "spec/domains/ibge/fixtures/estados.json",
        "spec/tools/catalog.py",
        "spec/VERSION",
        "spec/README.md",
        "spec/domains/cpf/rules.de.md",
        "spec/domains/cpf/notes/rules.en.md",
    ],
)
def test_a_spec_change_a_unit_reads_runs_everything(path: str) -> None:
    p = plan([path], {**UNITS, "docs": "docs"})
    assert [u["unit"] for u in p["units"]] == ["docs", "go", "lean", "rust", "ts"]


@pytest.mark.parametrize(
    "path",
    [
        "spec/domains/cpf/rules.en.md",
        "spec/domains/cpf/rules.pt-br.md",
        "spec/DECISIONS.md",
        "spec/decisions/DEC-1.md",
        "spec/decisions/source-gaps/cpf.md",
    ],
)
def test_spec_text_runs_no_unit_but_the_spec_checks(path: str) -> None:
    assert plan([path], {**UNITS, "docs": "docs"}) == {"units": []}


def test_evidence_runs_only_docs_which_shows_its_count() -> None:
    p = plan(["spec/evidence/index.json", "spec/evidence/dr/a.txt"], {**UNITS, "docs": "docs"})
    assert p == {"units": [{"unit": "docs", "dir": "docs"}]}


def test_spec_text_with_a_package_change_runs_that_package() -> None:
    assert [u["unit"] for u in plan(["spec/DECISIONS.md", "packages/ts/src/cpf.ts"], UNITS)["units"]] == ["ts"]


def test_spec_text_with_a_contract_change_runs_everything() -> None:
    files = ["spec/domains/cpf/rules.en.md", "spec/domains/cpf/contract.json"]
    assert [u["unit"] for u in plan(files, UNITS)["units"]] == ["go", "lean", "rust", "ts"]


def test_no_change_runs_nothing() -> None:
    assert plan([], UNITS) == {"units": []}


def test_prefix_is_a_directory() -> None:
    assert touched(["packages/tsx/a"], UNITS) == []


def test_a_lean_change_runs_every_package_too() -> None:
    assert [u["unit"] for u in plan(["proofs/Brasil/Cpf.lean"], {**UNITS, "docs": "docs"})["units"]] == [
        "go",
        "lean",
        "rust",
        "ts",
    ]


def test_a_file_moved_out_of_the_spec_still_runs_everything(tmp_path: Path) -> None:
    def git(*args: str) -> None:
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
        subprocess.run(["git", *identity, *args], cwd=tmp_path, check=True, capture_output=True)

    git("init", "-b", "main")
    (tmp_path / "spec").mkdir()
    (tmp_path / "docs").mkdir()
    (tmp_path / "spec/rules.md").write_text("one rule\n" * 20)
    git("add", ".")
    git("commit", "-m", "spec: a rule")
    git("switch", "-c", "work")
    git("mv", "spec/rules.md", "docs/rules.md")
    git("commit", "-m", "docs: move it")
    files = changed("main", tmp_path)
    assert files == ["docs/rules.md", "spec/rules.md"]
    assert len(plan(files, UNITS)["units"]) == len(UNITS)


def test_go_dir() -> None:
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


def test_touched_is_only_the_units_whose_files_changed() -> None:
    files = ["scripts/ci_plan.py", "proofs/Brasil/Cpf.lean", "packages/go/brasilinterface-apis/ibge/ibge.go"]
    assert touched(files, UNITS) == ["go", "lean"]


@pytest.mark.parametrize(
    "path", ["LICENSE", "NOTICE", "pyproject.toml", ".editorconfig", "new-folder/a.txt", "packages/zig/a"]
)
def test_a_path_no_rule_knows_runs_everything(path: str) -> None:
    assert len(plan([path], UNITS)["units"]) == len(UNITS)


@pytest.mark.parametrize("path", ["README.md", "AGENTS.md", ".agents/skills/x/SKILL.md", "release/allowed.json"])
def test_a_path_no_unit_reads_runs_nothing(path: str) -> None:
    assert plan([path], UNITS) == {"units": []}


def test_every_tracked_file_matches_a_rule() -> None:
    """A new folder must be placed: under a unit, in GLOBAL, or in NO_UNIT. Else it would run everything forever."""
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    units = all_units()
    loose = [
        f
        for f in out
        if not f.startswith(GLOBAL) and not no_unit(f) and not any(f.startswith(own_folders(d)) for d in units.values())
    ]
    assert loose == []
