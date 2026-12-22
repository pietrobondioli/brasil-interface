"""Build spec/data/cbo.json from the archived MTE CBO list, or check that it still matches.

Usage: python3 -I spec/tools/cbo_data.py [--write | --check]

The archived file is spec/evidence/mte-cbo-ocupacao.csv (latin-1, CRLF, ';'). The
bundled table keeps every row and both columns in file order. The only change is the
format: UTF-8, LF line ends, and one JSON array per row.
"""

import csv
import hashlib
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CSV = ROOT / "spec/evidence/mte-cbo-ocupacao.csv"
INDEX = ROOT / "spec/evidence/index.json"
OUT = ROOT / "spec/data/cbo.json"

HEAD = {
    "id": "data.cbo",
    "dataVersion": "2023-06-22",
    "sources": [
        {
            "id": "mte-cbo-ocupacao",
            "locator": "mte-cbo-ocupacao.csv, 2,694 data rows (CODIGO, TITULO), "
            "latin-1 with CRLF, file order kept; bundled as UTF-8 with LF",
        },
        {
            "id": "mte-cbo-lista",
            "locator": 'dataVersion: the date printed as "Data: 22/06/2023" on the first page',
        },
    ],
    "licence": "CC BY-ND 3.0 (MTE site footer); bundled unchanged under the owner decision "
    "in DEC-121; credit and licence notice in NOTICE and spec/data/cbo.NOTICE.md. "
    "Every package that bundles this file must ship spec/data/cbo.NOTICE.md with it. "
    "This is a done condition of the task that builds the CBO packages.",
    "rule": "cbo.R3",
    "columns": ["CODIGO", "TITULO"],
}


def build() -> str:
    """Return the text of spec/data/cbo.json built from the archived CSV."""
    text = CSV.read_bytes().decode("latin-1")
    rows = list(csv.reader(io.StringIO(text, newline=""), delimiter=";"))
    if rows[0] != HEAD["columns"]:
        sys.exit(f"cbo_data: header is {rows[0]}, expected {HEAD['columns']}")
    body = rows[1:]
    if any(len(r) != len(HEAD["columns"]) for r in body):
        sys.exit("cbo_data: a row does not have the header's number of columns")
    lines = [json.dumps(r, ensure_ascii=False) for r in body]
    head = json.dumps(HEAD, ensure_ascii=False, indent=2)[:-2]  # drop the closing brace
    return head + ',\n  "rows": [\n    ' + ",\n    ".join(lines) + "\n  ]\n}\n"


def check_archive() -> None:
    """Fail if the archived CSV no longer matches its sha256 in evidence/index.json."""
    entries = json.loads(INDEX.read_text(encoding="utf-8"))["sources"]
    entry = next(e for e in entries if e["id"] == "mte-cbo-ocupacao")
    digest = hashlib.sha256(CSV.read_bytes()).hexdigest()
    if digest != entry["parts"][0]["sha256"]:
        sys.exit("cbo_data: archived CSV does not match its sha256 in evidence/index.json")


def main() -> None:
    """Write the bundled table with --write, or check that it equals the archive."""
    check_archive()
    text = build()
    if "--write" in sys.argv:
        OUT.write_bytes(text.encode("utf-8"))
        sys.stdout.write(f"wrote {OUT.relative_to(ROOT)}\n")
        return
    if OUT.read_bytes() != text.encode("utf-8"):
        sys.exit(
            "cbo_data: spec/data/cbo.json does not equal the archived CSV; run with --write after a deliberate change"
        )
    sys.stdout.write("cbo_data: spec/data/cbo.json equals the archived CSV\n")


if __name__ == "__main__":
    main()
