"""Join the shards of a mutation run into one result per unit, for the ratchet.

A sharded unit leaves one `<unit>-<k>of<n>.json` per shard in RESULTS_DIR, each {"killed", "total"} over its own
mutants. When all n shards of a unit are there, they are summed into `<unit>.json`. A unit with a shard missing (a
cancelled or failed job) gets no result, so the ratchet reports it as a drop; its shards are removed either way.

Usage: python3 -I scripts/mutation_join.py RESULTS_DIR
"""

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

SHARD = re.compile(r"(?P<unit>.+)-(?P<k>\d+)of(?P<n>\d+)")


def join(results: Path) -> list[str]:
    """Write `<unit>.json` for each unit whose shards are all readable, and remove the shard files.

    Return the problems: a unit left without a result, and why.
    """
    shards: dict[tuple[str, int], dict[int, Path]] = defaultdict(dict)
    for path in sorted(results.glob("*.json")):
        found = SHARD.fullmatch(path.stem)
        if found:
            shards[found["unit"], int(found["n"])][int(found["k"])] = path
    problems: list[str] = []
    for (unit, n), files in shards.items():
        if set(files) != set(range(1, n + 1)):
            problems.append(f"{unit}: shards {sorted(files)} of {n}, a shard is missing; no result")
        else:
            try:
                total = {"killed": 0, "total": 0}
                for path in files.values():
                    data = json.loads(path.read_text(encoding="utf-8"))
                    total = {key: total[key] + data[key] for key in total}
            except (OSError, ValueError, KeyError, TypeError) as error:
                problems.append(f"{unit}: a shard is unreadable ({error.__class__.__name__}); no result")
            else:
                (results / f"{unit}.json").write_text(json.dumps(total), encoding="utf-8")
        for path in files.values():
            path.unlink()
    return problems


if __name__ == "__main__":
    for problem in join(Path(sys.argv[1])):
        sys.stdout.write(problem + "\n")
