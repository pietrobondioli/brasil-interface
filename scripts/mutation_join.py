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


def join(results: Path) -> None:
    """Write `<unit>.json` for each unit whose shards are all there, and remove the shard files."""
    shards: dict[tuple[str, int], dict[int, Path]] = defaultdict(dict)
    for path in sorted(results.glob("*.json")):
        found = SHARD.fullmatch(path.stem)
        if found:
            shards[found["unit"], int(found["n"])][int(found["k"])] = path
    for (unit, n), files in shards.items():
        if set(files) == set(range(1, n + 1)):
            total = {"killed": 0, "total": 0}
            for path in files.values():
                data = json.loads(path.read_text(encoding="utf-8"))
                total = {key: total[key] + data[key] for key in total}
            (results / f"{unit}.json").write_text(json.dumps(total), encoding="utf-8")
        else:
            sys.stderr.write(f"{unit}: shards {sorted(files)} of {n}; no result\n")
        for path in files.values():
            path.unlink()


if __name__ == "__main__":
    join(Path(sys.argv[1]))
