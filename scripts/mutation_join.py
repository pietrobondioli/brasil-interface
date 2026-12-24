"""Join the shards of a mutation run into one result per unit, for the ratchet.

A sharded unit leaves one `<unit>-<k>of<n>.json` per shard in RESULTS_DIR, each {"killed", "total"} over its own
mutants. When all n shards of a unit are there, they are summed into `<unit>.json`. A unit with a shard missing (a
cancelled or failed job), or with shards that disagree on n, gets no result, so the ratchet reports it as a drop; its
shards are removed either way.

Usage: python3 -I scripts/mutation_join.py RESULTS_DIR
"""

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

SHARD = re.compile(r"(?P<unit>.+)-(?P<k>\d+)of(?P<n>\d+)")


def read_counts(path: Path) -> dict[str, int]:
    """Return one shard's counts. A count that is not an integer (a JSON boolean is one) is an error."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if not all(type(data[key]) is int for key in ("killed", "total")):
        msg = "a count is not an integer"
        raise TypeError(msg)
    return {"killed": data["killed"], "total": data["total"]}


def judge(unit: str, groups: dict[int, dict[int, Path]]) -> tuple[dict[str, int] | None, str | None]:
    """Return the unit's total, or None and the reason it has none."""
    if len(groups) > 1:
        return None, f"{unit}: shards of {sorted(groups)} parts disagree; no result"
    ((n, files),) = groups.items()
    if set(files) != set(range(1, n + 1)):
        return None, f"{unit}: shards {sorted(files)} of {n}, a shard is missing; no result"
    try:
        counts = [read_counts(path) for path in files.values()]
    except (OSError, ValueError, KeyError, TypeError) as error:
        return None, f"{unit}: a shard is unreadable ({error.__class__.__name__}); no result"
    if any(c["total"] == 0 for c in counts):
        return None, f"{unit}: a shard has no mutant; no result"
    return {key: sum(c[key] for c in counts) for key in ("killed", "total")}, None


def join(results: Path) -> list[str]:
    """Write `<unit>.json` for each unit with a result, and remove the shard files.

    Return the problems: a unit left without a result, and why.
    """
    shards: dict[str, dict[int, dict[int, Path]]] = defaultdict(lambda: defaultdict(dict))
    for path in sorted(results.glob("*.json")):
        found = SHARD.fullmatch(path.stem)
        if found:
            shards[found["unit"]][int(found["n"])][int(found["k"])] = path
    problems: list[str] = []
    for unit, groups in sorted(shards.items()):
        total, problem = judge(unit, groups)
        if problem is not None:
            problems.append(problem)
        else:
            (results / f"{unit}.json").write_text(json.dumps(total), encoding="utf-8")
        for files in groups.values():
            for path in files.values():
                path.unlink()
    return problems


if __name__ == "__main__":
    for problem in join(Path(sys.argv[1])):
        sys.stdout.write(problem + "\n")
