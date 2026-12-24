"""Tests for ci_plan."""

import json
import os
import shutil
import subprocess
from functools import partial
from pathlib import Path

import pytest
from ci_plan import (
    GLOBAL,
    ROOT,
    all_units,
    changed,
    main,
    no_unit,
    own_folders,
    plan,
    pushed_base,
    touched,
    unit_dir,
    with_target,
)

UNITS = {"ts": "packages/ts", "rust": "packages/rust", "lean": "proofs", "go": "packages/go/brasilinterface"}


def _git(root: Path, *args: str) -> None:
    identity = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", *identity, *args], cwd=root, check=True, capture_output=True)


def _commit(root: Path, path: str) -> None:
    (root / path).parent.mkdir(parents=True, exist_ok=True)
    (root / path).write_text(path)
    _git(root, "add", ".")
    _git(root, "commit", "-m", f"change {path}")


def _branch_repo(root: Path) -> None:
    """Make main with one commit, then branch work with one commit of its own."""
    _git(root, "init", "-b", "main")
    _commit(root, "packages/ts/a.ts")
    _git(root, "switch", "-c", "work")
    _commit(root, "packages/rust/b.rs")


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
    git = partial(_git, tmp_path)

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


@pytest.mark.parametrize("target", ["pre-push", "full"])
def test_every_changed_unit_is_linted_when_a_command_in_the_loop_reads_stdin(tmp_path: Path, target: str) -> None:
    """Two units changed. The stand-in nix reads stdin, as a real command may: both units must still run."""
    shutil.copy(ROOT / "Makefile", tmp_path / "Makefile")
    (tmp_path / "scripts").mkdir()
    shutil.copy(ROOT / "scripts/ci_plan.py", tmp_path / "scripts/ci_plan.py")
    for unit in ["packages/ts", "packages/rust"]:
        (tmp_path / unit).mkdir(parents=True)
        (tmp_path / unit / "Makefile").write_text("fmt:\nlint:\nci:\n")
    _git(tmp_path, "init", "-b", "main")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "base")
    _git(tmp_path, "switch", "-c", "work")
    _commit(tmp_path, "packages/ts/a.ts")
    _commit(tmp_path, "packages/rust/b.rs")

    stub = tmp_path / "bin" / "nix"
    stub.parent.mkdir()
    stub.write_text(
        "#!/bin/sh\n"
        "# Stands in for nix: the repo shell is skipped; a unit shell logs its name and reads stdin.\n"
        '[ "$2" = .#repo ] && exit 0\n'
        'echo "$2" >> "$LOG"\n'
        "cat > /dev/null\n"
    )
    stub.chmod(0o755)
    log = tmp_path / "shells.log"
    env = {**os.environ, "PATH": f"{stub.parent}{os.pathsep}{os.environ['PATH']}", "LOG": str(log)}
    subprocess.run(["make", target, "BASE=main"], cwd=tmp_path, env=env, check=True)
    assert set(log.read_text().split()) == {".#ts", ".#rust"}


def test_pushed_base_is_main_when_the_branch_was_never_pushed(tmp_path: Path) -> None:
    _branch_repo(tmp_path)
    assert pushed_base(tmp_path) == "origin/main"


def test_pushed_base_is_the_last_push_of_the_branch(tmp_path: Path) -> None:
    _branch_repo(tmp_path)
    _git(tmp_path, "update-ref", "refs/remotes/origin/work", "HEAD")  # what a push leaves behind
    _commit(tmp_path, "packages/go/brasilinterface/c.go")
    assert pushed_base(tmp_path) == "origin/work"
    assert changed("origin/work", tmp_path) == ["packages/go/brasilinterface/c.go"]


def test_pushed_base_after_merging_main_is_still_the_last_push(tmp_path: Path) -> None:
    _branch_repo(tmp_path)
    _git(tmp_path, "update-ref", "refs/remotes/origin/work", "HEAD")
    _git(tmp_path, "switch", "main")
    _commit(tmp_path, "proofs/Brasil/Cpf.lean")
    _git(tmp_path, "switch", "work")
    _git(tmp_path, "merge", "--no-edit", "main")
    _commit(tmp_path, "packages/go/brasilinterface/c.go")
    assert pushed_base(tmp_path) == "origin/work"
    assert changed("origin/work", tmp_path) == ["packages/go/brasilinterface/c.go", "proofs/Brasil/Cpf.lean"]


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


def test_all_plans_every_unit(capsys: pytest.CaptureFixture[str]) -> None:
    """A push with no commit to compare with runs every unit: --all lists them all, in the plan's shape."""
    main(["--all"])
    units = json.loads(capsys.readouterr().out)["units"]
    assert [u["unit"] for u in units] == sorted(all_units())
    assert all(u["dir"] == all_units()[u["unit"]] for u in units)
