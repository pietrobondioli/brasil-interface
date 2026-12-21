"""Compare nightly mutation scores with the committed baseline.

Each unit's `make mutation` writes `<unit dir>/mutation.json`: {"killed": int, "total": int}.
The baseline (.github/mutation-baseline.json) maps unit -> lowest accepted score in percent.
A score below its baseline is a drop, and so are a baseline unit with no result and a run with no mutant:
the report says so and the exit code is 1, so the
workflow opens an issue. A score above the baseline is reported as room to raise it.

Usage: python3 -I scripts/mutation_ratchet.py BASELINE RESULTS_DIR
RESULTS_DIR holds one `<unit>.json` per unit (the workflow collects them there).
"""

import json
import sys
from pathlib import Path

TOLERANCE = 0.5  # percentage points; tools are not fully deterministic


def score(result: dict[str, int]) -> float:
    """Return the mutation score in percent (0 when nothing was mutated: such a run measured nothing)."""
    return 0.0 if result["total"] == 0 else round(100 * result["killed"] / result["total"], 2)


def compare(baseline: dict[str, float], results: dict[str, dict[str, int]]) -> tuple[list[str], list[str]]:
    """Return (drops, raises): report lines for scores below and above their baseline."""
    drops: list[str] = []
    raises: list[str] = []
    drops += [f"{unit}: no result (baseline {baseline[unit]}%)" for unit in sorted(baseline.keys() - results.keys())]
    for unit, result in sorted(results.items()):
        now, floor = score(result), baseline.get(unit, 0.0)
        line = f"{unit}: {now}% (baseline {floor}%, {result['killed']}/{result['total']} killed)"
        if now < floor - TOLERANCE or result["total"] == 0:
            drops.append(line)
        elif now > floor + TOLERANCE:
            raises.append(line)
    return drops, raises


def main(argv: list[str]) -> int:
    """Print the report; exit 1 when any unit dropped."""
    baseline = json.loads(Path(argv[0]).read_text())
    results = {p.stem: json.loads(p.read_text()) for p in sorted(Path(argv[1]).glob("*.json"))}
    drops, raises = compare(baseline, results)
    lines = ["## Mutation scores", ""]
    lines += ["Dropped below the baseline:", *[f"- {d}" for d in drops], ""] if drops else []
    lines += (
        ["Above the baseline (raise it in .github/mutation-baseline.json):", *[f"- {r}" for r in raises]]
        if raises
        else []
    )
    if not drops and not raises:
        lines.append("Every unit is at its baseline.")
    sys.stdout.write("\n".join(lines) + "\n")
    return 1 if drops else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
