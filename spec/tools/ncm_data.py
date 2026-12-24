"""Build the NCM item table from the archived Siscomex file, or check that it still matches.

Usage: python3 -I spec/tools/ncm_data.py [--write | --check]

The archived file is spec/evidence/siscomex-ncm.json. It is checked against its sha256 in
spec/evidence/index.json. Every row of `Nomenclaturas` ends in one of two places:

- used: a code of ten characters `NNNN.NN.NN` (an item, ncm.R2). 10,516 rows.
- out: any other code (ncm.R2 says they are not items). Chapters (2 characters), headings (`NN.NN`),
  subheadings (`NNNN.N`), subpositions (`NNNN.NN`) and subdivisions (`NNNN.NN.N`).

The check reads the codes twice: from the parsed JSON, and by a search of the raw text. The two sets
must match. The table keeps the codes only. No function returns a description.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Final

ROOT: Final = Path(__file__).resolve().parents[2]
INDEX: Final = ROOT / "spec/evidence/index.json"
SOURCE: Final = ROOT / "spec/evidence/siscomex-ncm.json"
SOURCE_ID: Final = "siscomex-ncm"
OUT: Final = ROOT / "spec/data/ncm.json"
AS_OF: Final = date(2026, 12, 20)  # the file says it is "Vigente em 20/12/2026" (DEC-132)
LICENCE: Final = "No licence stated in the file (DEC-133). Legal act: Resolução Gecex 948/2026."
ITEM_RE: Final = re.compile(r"^\d{4}\.\d{2}\.\d{2}$")
RAW_RE: Final = re.compile(rb'"Codigo":"([^"]*)"')
ITEM_COUNT: Final = 10516
LEVELS: Final = {2: "chapter", 5: "heading", 6: "subheading", 7: "subposition", 9: "subdivision"}


def check_archive() -> dict[str, list[dict[str, str]]]:
    """Return the parsed file, after checking it against its sha256 in the index."""
    entries: list[dict[str, object]] = json.loads(INDEX.read_text(encoding="utf-8"))["sources"]
    entry = next(e for e in entries if e["id"] == SOURCE_ID)
    parts = entry["parts"]
    data = SOURCE.read_bytes()
    if not isinstance(parts, list) or hashlib.sha256(data).hexdigest() != parts[0]["sha256"]:
        sys.exit("ncm_data: siscomex-ncm.json does not match its sha256 in evidence/index.json")
    parsed: dict[str, list[dict[str, str]]] = json.loads(data)
    return parsed


def parse_date(text: str) -> date:
    """Return the date of a DD/MM/YYYY string."""
    day, month, year = map(int, text.split("/"))
    return date(year, month, day)


def check_dates(rows: list[dict[str, str]]) -> None:
    """Fail unless every row is in force on AS_OF and has no end date."""
    for r in rows:
        start = parse_date(r["Data_Inicio"])
        end = parse_date(r["Data_Fim"])
        if start > AS_OF or end != date(9999, 12, 31):
            sys.exit(f"ncm_data: row {r['Codigo']} is not in force on {AS_OF}")


def build() -> str:
    """Return the text of spec/data/ncm.json."""
    raw = check_archive()
    rows: list[dict[str, str]] = raw["Nomenclaturas"]
    codes = [r["Codigo"] for r in rows]
    check_dates(rows)
    items = [c for c in codes if ITEM_RE.match(c)]
    second = [m.decode("ascii") for m in RAW_RE.findall(SOURCE.read_bytes())]
    if second != codes:
        sys.exit("ncm_data: the parsed reading and the raw reading disagree")
    if len(items) != ITEM_COUNT or len(set(items)) != len(items):
        sys.exit(f"ncm_data: {len(items)} items, expected {ITEM_COUNT} distinct items")
    out = Counter(LEVELS.get(len(c), "other") for c in codes if not ITEM_RE.match(c))
    if "other" in out:
        sys.exit("ncm_data: a code is neither an item nor a known level")
    head = {
        "id": "data.ncm",
        "dataVersion": AS_OF.isoformat(),
        "sources": [
            {
                "id": SOURCE_ID,
                "locator": "Nomenclaturas[].Codigo, 10 characters NNNN.NN.NN: 10,516 items used. Out, not items "
                f"(ncm.R2): {out['chapter']} chapters, {out['heading']} headings, {out['subheading']} subheadings, "
                f"{out['subposition']} subpositions, {out['subdivision']} subdivisions. Descriptions not kept",
            }
        ],
        "licence": LICENCE,
        "copyDuty": {
            "needs": "none",
            "reason": (
                "Legal act, Resolução Gecex 948/2026. Lei 9.610/1998, art. 8 IV, excludes it from copyright "
                "(DEC-133). The file states no licence."
            ),
        },
        "rule": "ncm.R2",
        "columns": ["code"],
    }
    lines = [json.dumps([c], ensure_ascii=False) for c in items]
    text = json.dumps(head, ensure_ascii=False, indent=2)[:-2]  # drop the closing brace
    return text + ',\n  "rows": [\n    ' + ",\n    ".join(lines) + "\n  ]\n}\n"


def main() -> None:
    """Write the table with --write, or fail with --check when it differs from the build."""
    mode = sys.argv[1] if len(sys.argv) > 1 else "--check"
    if mode not in ("--write", "--check"):
        sys.exit("usage: ncm_data.py [--write | --check]")
    text = build()
    if mode == "--write":
        OUT.write_text(text, encoding="utf-8")
    elif not OUT.exists() or OUT.read_text(encoding="utf-8") != text:
        sys.exit("ncm_data: spec/data/ncm.json is out of date; run with --write")


if __name__ == "__main__":
    main()
