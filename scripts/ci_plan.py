"""Plan which CI units run for a change.

A unit is a directory with a Makefile that has a `ci` target and a Nix dev
shell of the same name: packages/<lang>, proofs (lean), docs, tools, and
packages/go/brasilinterface (go: the directory is the Go module path).

Usage:
  python3 -I scripts/ci_plan.py [BASE]     JSON plan for the change since BASE (default origin/main):
                                           {"units": [{"unit": "ts", "dir": "packages/ts"}, ...]}
  python3 -I scripts/ci_plan.py --all      the same JSON with every unit, for a push that has no commit to compare with
  python3 -I scripts/ci_plan.py --touched [BASE]
                                           the units whose own files changed, one name per line (the pre-push gate);
                                           BASE defaults to the last push of this branch, see pushed_base
  python3 -I scripts/ci_plan.py --dir UNIT print the directory of one unit
  python3 -I scripts/ci_plan.py --with-target T
                                           JSON list of the units whose Makefile has target T (e.g. mutation)
"""

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import TypedDict


class Unit(TypedDict):
    """One unit to run."""

    unit: str
    dir: str


class Plan(TypedDict):
    """What CI runs for a change."""

    units: list[Unit]


ROOT = Path(__file__).resolve().parent.parent
# Units whose directory is not packages/<unit>.
SPECIAL = {"lean": "proofs", "docs": "docs", "tools": "tools", "go": "packages/go/brasilinterface"}
# A change under any of these runs every unit: they feed codegen or the CI itself, or packages ship or read them
# (LICENSE, NOTICE, the root tool config, line endings).
GLOBAL = (
    "spec/",
    "tools/",
    "scripts/",
    ".github/",
    "flake.nix",
    "flake.lock",
    "Makefile",
    "LICENSE",
    "NOTICE",
    "pyproject.toml",
    ".editorconfig",
    ".gitattributes",
)
# Spec files no unit reads: only spec/tools (the repo job) does. A change to one runs no unit, except that codegen
# counts the evidence files into the docs site's stats, so evidence runs docs.
RULES_TEXT = re.compile(r"spec/domains/[^/]+/rules\.(en|pt-br)\.md")
EVIDENCE = "spec/evidence/"
DECISIONS = ("spec/DECISIONS.md", "spec/decisions/")


# Paths outside every unit that no unit, package build or tool config reads: a change to one runs only the repo checks.
# A path in no unit, GLOBAL or NO_UNIT runs every unit, and a test fails until it is placed. A trailing slash: a folder.
NO_UNIT = ("README.md", "AGENTS.md", "CLAUDE.md", ".gitignore", ".gitleaks.toml", ".agents/", ".githooks/", "release/")


def no_unit(path: str) -> bool:
    """Return whether a path is one of NO_UNIT."""
    return any(path == p or (p.endswith("/") and path.startswith(p)) for p in NO_UNIT)


def text_only(path: str) -> bool:
    """Return whether a path is spec text that no unit reads."""
    return path == DECISIONS[0] or path.startswith((DECISIONS[1], EVIDENCE)) or RULES_TEXT.fullmatch(path) is not None


def all_units(root: Path = ROOT) -> dict[str, str]:
    """Return every unit present in the tree, by name."""
    special_dirs = set(SPECIAL.values())
    units = {
        p.parent.name: p.parent.relative_to(root).as_posix()
        for p in sorted(root.glob("packages/*/Makefile"))
        if p.parent.relative_to(root).as_posix() not in special_dirs
    }
    units.update({unit: d for unit, d in SPECIAL.items() if (root / d / "Makefile").exists()})
    return units


def unit_dir(unit: str) -> str:
    """Return the directory of a unit, present or not."""
    return SPECIAL.get(unit, f"packages/{unit}")


def with_target(target: str, root: Path = ROOT) -> list[Unit]:
    """Return the units whose Makefile defines TARGET."""
    rule = re.compile(rf"^{re.escape(target)}:", re.MULTILINE)
    return [
        {"unit": u, "dir": d}
        for u, d in sorted(all_units(root).items())
        if rule.search((root / d / "Makefile").read_text())
    ]


def changed(base: str, root: Path = ROOT) -> list[str]:
    """Return the files changed on this branch since it left BASE. A rename is its old path and its new one."""
    out = subprocess.run(
        ["git", "diff", "--name-only", "--no-renames", f"{base}...HEAD"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    )
    return [line for line in out.stdout.splitlines() if line]


def pushed_base(root: Path = ROOT) -> str:
    """Return the last push of this branch, origin/<branch>, or origin/main when the branch was never pushed."""
    branch = subprocess.run(
        ["git", "branch", "--show-current"], cwd=root, capture_output=True, text=True, check=True
    ).stdout.strip()
    pushed = subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{branch}"],
        cwd=root,
        capture_output=True,
        check=False,
    )
    return f"origin/{branch}" if pushed.returncode == 0 else "origin/main"


def own_folders(unit_dir: str) -> tuple[str, str]:
    """Return the folders a unit owns. The Go module of the network clients is the folder next to its unit."""
    return f"{unit_dir}/", f"{unit_dir}-apis/"


def touched(files: list[str], units: dict[str, str]) -> list[str]:
    """Return the units whose own files changed, by name."""
    return sorted(u for u, d in units.items() if any(f.startswith(own_folders(d)) for f in files))


def plan(files: list[str], units: dict[str, str]) -> Plan:
    """Return the units a change touches: all of them for a GLOBAL path not text_only, or for an unknown path."""
    own = set(touched(files, units))
    owned = {f for f in files if any(f.startswith(own_folders(d)) for d in units.values())}
    everything = any(
        (f.startswith(GLOBAL) and not text_only(f)) or (f not in owned and not f.startswith(GLOBAL) and not no_unit(f))
        for f in files
    )
    docs = any(f.startswith(EVIDENCE) for f in files)
    # The Lean oracle judges every package, so a change to it runs each package and its differential.
    oracle = any(f.startswith("proofs/") for f in files)
    picked = {
        u
        for u, d in units.items()
        if everything or (oracle and d.startswith("packages/")) or (docs and u == "docs") or u in own
    }
    return {"units": [{"unit": u, "dir": units[u]} for u in sorted(picked)]}


def main(argv: list[str]) -> None:
    """Print the plan, the touched units (--touched), one unit directory (--dir), or the units with a target."""
    if argv[:1] == ["--dir"]:
        sys.stdout.write(unit_dir(argv[1]) + "\n")
        return
    if argv[:1] == ["--touched"]:
        base = argv[1] if argv[1:] else pushed_base()
        sys.stdout.write("".join(f"{u}\n" for u in touched(changed(base), all_units())))
        return
    if argv[:1] == ["--all"]:
        sys.stdout.write(json.dumps({"units": [{"unit": u, "dir": d} for u, d in sorted(all_units().items())]}) + "\n")
        return
    if argv[:1] == ["--with-target"]:
        sys.stdout.write(json.dumps(with_target(argv[1])) + "\n")
        return
    base = argv[0] if argv else "origin/main"
    sys.stdout.write(json.dumps(plan(changed(base), all_units())) + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
