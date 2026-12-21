"""Plan which CI units run for a change.

A unit is a directory with a Makefile that has a `ci` target and a Nix dev
shell of the same name: packages/<lang>, proofs (lean), docs, tools, and
packages/go/brasilinterface (go: the directory is the Go module path).

Usage:
  python3 -I scripts/ci_plan.py [BASE]     JSON plan for the change since BASE (default origin/main):
                                           {"units": [{"unit": "ts", "dir": "packages/ts"}, ...], "spec": true}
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
    spec: bool


ROOT = Path(__file__).resolve().parent.parent
# Units whose directory is not packages/<unit>.
SPECIAL = {"lean": "proofs", "docs": "docs", "tools": "tools", "go": "packages/go/brasilinterface"}
# A change under any of these runs every unit: they feed codegen or the CI itself.
GLOBAL = ("spec/", "tools/", "scripts/", ".github/", "flake.nix", "flake.lock", "Makefile")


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


def plan(files: list[str], units: dict[str, str]) -> Plan:
    """Return the units a change touches; a change to a GLOBAL path touches all of them."""
    everything = any(f.startswith(GLOBAL) for f in files)
    # The Lean oracle judges every package, so a change to it runs each package and its differential.
    oracle = any(f.startswith("proofs/") for f in files)
    # The Go module of the network clients is the folder next to its unit; the other languages nest theirs.
    folders = {u: (f"{d}/", f"{d}-apis/") for u, d in units.items()}
    picked = {
        u
        for u, own in folders.items()
        if everything or (oracle and units[u].startswith("packages/")) or any(f.startswith(own) for f in files)
    }
    return {"units": [{"unit": u, "dir": units[u]} for u in sorted(picked)], "spec": everything}


def main(argv: list[str]) -> None:
    """Print the plan, one unit directory (--dir), or the units with a target (--with-target)."""
    if argv[:1] == ["--dir"]:
        sys.stdout.write(unit_dir(argv[1]) + "\n")
        return
    if argv[:1] == ["--with-target"]:
        sys.stdout.write(json.dumps(with_target(argv[1])) + "\n")
        return
    base = argv[0] if argv else "origin/main"
    sys.stdout.write(json.dumps(plan(changed(base), all_units())) + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
