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
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CSV = ROOT / "spec/evidence/mte-cbo-ocupacao.csv"
INDEX = ROOT / "spec/evidence/index.json"
OUT = ROOT / "spec/data/cbo.json"
NOTICE = ROOT / "spec/data/cbo.NOTICE.md"
BANKS_NOTICE = ROOT / "spec/data/banks.NOTICE.md"
ROOT_NOTICE = ROOT / "NOTICE"
# Every package that bundles a table ships a copy of its notice (DEC-203): the CBO table's notice (DEC-121)
# and the bank table's (DEC-66). Every package also ships a copy of the root NOTICE, next to its LICENSE.
# Each entry is (copy, notice it must equal).
NOTICE_COPIES = (
    [
        (ROOT / p, NOTICE)
        for p in (
            "packages/ts/cbo.NOTICE.md",
            "packages/python/cbo.NOTICE.md",
            "packages/ruby/cbo.NOTICE.md",
            "packages/go/brasilinterface/cbo/cbo.NOTICE.md",
            "packages/java/src/main/resources/cbo.NOTICE.md",
            "packages/csharp/cbo.NOTICE.md",
            "packages/php/cbo.NOTICE.md",
            "packages/dart/cbo.NOTICE.md",
            "packages/elixir/cbo.NOTICE.md",
            "packages/rust/core/cbo.NOTICE.md",
            "docs/src/lib/cbo.NOTICE.md",
        )
    ]
    + [
        (ROOT / p, BANKS_NOTICE)
        for p in (
            "packages/ts/banks.NOTICE.md",
            "packages/python/banks.NOTICE.md",
            "packages/ruby/banks.NOTICE.md",
            "packages/go/brasilinterface/bank/banks.NOTICE.md",
            "packages/java/src/main/resources/banks.NOTICE.md",
            "packages/csharp/banks.NOTICE.md",
            "packages/php/banks.NOTICE.md",
            "packages/dart/banks.NOTICE.md",
            "packages/elixir/banks.NOTICE.md",
            "packages/rust/core/banks.NOTICE.md",
            "docs/src/lib/banks.NOTICE.md",
        )
    ]
    + [
        (ROOT / p, ROOT_NOTICE)
        for p in (
            "packages/csharp/src/BrasilInterface/NOTICE",
            "packages/csharp/apis/src/BrasilInterface.Apis/NOTICE",
            "packages/dart/NOTICE",
            "packages/dart/apis/NOTICE",
            "packages/elixir/NOTICE",
            "packages/elixir/apis/NOTICE",
            "packages/go/brasilinterface/NOTICE",
            "packages/go/brasilinterface-apis/NOTICE",
            "packages/java/NOTICE",
            "packages/java/apis/NOTICE",
            "packages/java/apis/src/main/resources/NOTICE",
            "packages/java/src/main/resources/NOTICE",
            "packages/php/NOTICE",
            "packages/php/apis/NOTICE",
            "packages/python/NOTICE",
            "packages/python/apis/NOTICE",
            "packages/ruby/NOTICE",
            "packages/ruby/apis/NOTICE",
            "packages/rust/apis/NOTICE",
            "packages/rust/cli/NOTICE",
            "packages/rust/core/NOTICE",
            "packages/ts/NOTICE",
            "packages/ts/apis/NOTICE",
        )
    ]
)
CSV_HEADER = ["CODIGO", "TITULO"]
ROWS = 2694  # the MTE list (cbo.R1, cbo.R3)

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
    "licence": "CC BY-ND 3.0 (MTE site footer); bundled with the rows unchanged under the owner decision "
    "in DEC-121. Credit and licence notice in NOTICE and "
    "spec/data/cbo.NOTICE.md. Every package that bundles this file must ship spec/data/cbo.NOTICE.md with it.",
    "copyDuty": {
        "needs": "notice",
        "reason": (
            "CC BY-ND 3.0 asks for the credit and the licence notice with an unchanged copy (DEC-121). "
            "The notice is spec/data/cbo.NOTICE.md."
        ),
    },
    "rule": "cbo.R3",
    "columns": ["CODIGO", "TITULO"],
}


def build() -> str:
    """Return the text of spec/data/cbo.json built from the archived CSV."""
    text = CSV.read_bytes().decode("latin-1")
    rows = list(csv.reader(io.StringIO(text, newline=""), delimiter=";"))
    if rows[0] != CSV_HEADER:
        sys.exit(f"cbo_data: header is {rows[0]}, expected {CSV_HEADER}")
    body = rows[1:]
    if len(body) != ROWS:
        sys.exit(f"cbo_data: {len(body)} rows, expected {ROWS}")
    if any(len(r) != len(CSV_HEADER) for r in body):
        sys.exit("cbo_data: a row does not have the header's number of columns")
    codes = [r[0] for r in body]
    if any(not re.fullmatch(r"[0-9]{6}", c) for c in codes) or len(set(codes)) != len(codes):
        sys.exit("cbo_data: a code is not six ASCII digits, or a code repeats (cbo.R1)")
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
        for copy, notice in NOTICE_COPIES:
            copy.write_bytes(notice.read_bytes())
        sys.stdout.write(f"wrote {OUT.relative_to(ROOT)} and {len(NOTICE_COPIES)} notice copies\n")
        return
    for copy, notice in NOTICE_COPIES:
        if not copy.exists() or copy.read_bytes() != notice.read_bytes():
            sys.exit(
                f"cbo_data: {copy.relative_to(ROOT)} is missing or not equal to {notice.relative_to(ROOT)}; run --write"
            )
    if OUT.read_bytes() != text.encode("utf-8"):
        sys.exit(
            "cbo_data: spec/data/cbo.json does not equal the archived CSV; run with --write after a deliberate change"
        )
    sys.stdout.write("cbo_data: spec/data/cbo.json equals the archived CSV\n")


if __name__ == "__main__":
    main()
