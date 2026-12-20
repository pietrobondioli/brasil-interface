"""Plan which CI units run for a change.

A unit is a directory with a Makefile that has a `ci` target and a Nix dev
shell of the same name: packages/<lang>, verify (lean), docs, and
packages/brasilinterface (go: the directory is the Go module path).

Usage: python3 -I scripts/ci_plan.py [BASE]   (default BASE: origin/main)
Prints JSON: {"units": [{"unit": "ts", "dir": "packages/ts"}, ...], "spec": true}
"""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPECIAL = {"lean": "verify", "docs": "docs", "go": "packages/brasilinterface"}
# A change under any of these runs every unit: they feed codegen or the CI itself.
GLOBAL = ("spec/", "spec-draft/", "tools/", "scripts/", ".github/", "flake.nix", "flake.lock", "Makefile")


def all_units() -> dict[str, str]:
    special_dirs = set(SPECIAL.values())
    units = {
        p.parent.name: str(p.parent.relative_to(ROOT))
        for p in sorted(ROOT.glob("packages/*/Makefile"))
        if str(p.parent.relative_to(ROOT)) not in special_dirs
    }
    for unit, d in SPECIAL.items():
        if (ROOT / d / "Makefile").exists():
            units[unit] = d
    return units


def changed(base: str) -> list[str]:
    out = subprocess.run(
        ["git", "diff", "--name-only", f"{base}...HEAD"], cwd=ROOT, capture_output=True, text=True, check=True
    )
    return [line for line in out.stdout.splitlines() if line]


def plan(files: list[str], units: dict[str, str]) -> dict:
    everything = any(f.startswith(GLOBAL) for f in files)
    picked = set(units) if everything else {u for u, d in units.items() if any(f.startswith(d + "/") for f in files)}
    return {
        "units": [{"unit": u, "dir": units[u]} for u in sorted(picked)],
        "spec": everything,
    }


def main() -> None:
    base = sys.argv[1] if len(sys.argv) > 1 else "origin/main"
    print(json.dumps(plan(changed(base), all_units())))


if __name__ == "__main__":
    main()
