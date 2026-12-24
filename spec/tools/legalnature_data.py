"""Build spec/data/legalNature.json from the archived CONCLA TNJ 2021 text, or check that it still matches.

Usage: python3 -I spec/tools/legalnature_data.py [--write | --check]

The source is spec/evidence/concla-natureza-juridica.txt, the text layer of the archived PDF. Its sha256 is in
spec/evidence/index.json. Every non-blank line is one of three things, and any other line stops the build:
- a code row `NNN-D - denominação`: used, one table row, with the code in its four digits (`NNND`, R8);
- a category heading `N - Nome`: used, the category names in the contract (R10);
- page furniture (page markers, the title and the running heads): out, not data.

The table keeps every code in file order, which is ascending (C-NULL-2). The dataVersion is the PDF's
CreationDate, 2022-05-24 (DEC-221).
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Final

ROOT: Final = Path(__file__).resolve().parents[2]
TEXT: Final = ROOT / "spec/evidence/concla-natureza-juridica.txt"
PDF: Final = ROOT / "spec/evidence/concla-natureza-juridica.pdf"
INDEX: Final = ROOT / "spec/evidence/index.json"
CONTRACT: Final = ROOT / "spec/domains/legalNature/contract.json"
OUT: Final = ROOT / "spec/data/legalNature.json"
SOURCE_ID: Final = "concla-natureza-juridica"
CREATED: Final = b"D:20220524"  # the PDF's CreationDate, the dataVersion (DEC-221)
EXPECTED_CODES: Final = 92  # the TNJ 2021 prints 92 codes (R9)

ROW: Final = re.compile(r"^(\d{3})-(\d) - (\S.*)$")
HEADING: Final = re.compile(r"^([1-5]) ?- +(\S.*)$")
FURNITURE: Final = re.compile(
    r"^(\[page \d+\]|TABELA DE NATUREZA JURÍDICA 2021"
    r"|Estrutura Detalhada \(códigos e denominações\)"
    r"|\d+ Tabela de Natureza Jurídica 2021 \u2013 Estrutura Detalhada)$"
)

HEAD: Final = {
    "id": "data.legalNature",
    "dataVersion": "2022-05-24",
    "sources": [
        {
            "id": SOURCE_ID,
            "locator": "p. 1-2, estrutura detalhada: linhas `NNN-D - denominação` (92 códigos, forma `NNND`, R8); "
            "cabeçalhos `N - Nome` são as categorias (R10)",
        }
    ],
    "licence": "CONCLA TNJ 2021: no licence stated in the archived copy (DEC-133)",
    "copyDuty": {
        "needs": "none",
        "reason": (
            "CONCLA TNJ 2021 text. No licence is stated in the archived copy (DEC-133), and no credit is "
            "decided. Open for the owner."
        ),
    },
    "rule": "legalNature.R9",
    "columns": ["code", "description", "category"],
}


def read_source() -> tuple[list[list[str]], dict[str, str]]:
    """Return the code rows and the category headings, and stop on any line that is neither."""
    rows: list[list[str]] = []
    headings: dict[str, str] = {}
    group: str | None = None
    for number, line in enumerate(TEXT.read_text(encoding="utf-8").splitlines(), 1):
        text = line.strip()
        if not text or FURNITURE.match(text):
            continue
        heading = HEADING.match(text)
        if heading:
            group = str(heading.group(1))
            headings[group] = heading.group(2).strip()
            continue
        row = ROW.match(text)
        if row is None:
            sys.exit(f"legalnature_data: line {number} is neither a code, a heading nor page furniture: {text!r}")
        code, description = row.group(1) + row.group(2), row.group(3).strip()
        if group is None or row.group(1)[0] != group:
            sys.exit(f"legalnature_data: line {number}: code {code} is not under its category heading")
        rows.append([code, description, group])
    return rows, headings


def check_archive() -> None:
    """Fail if the archived PDF does not match its sha256 in evidence/index.json, or lacks the CreationDate."""
    entries = json.loads(INDEX.read_text(encoding="utf-8"))["sources"]
    entry = next(e for e in entries if e["id"] == SOURCE_ID)
    data = PDF.read_bytes()
    if hashlib.sha256(data).hexdigest() != entry["parts"][0]["sha256"]:
        sys.exit("legalnature_data: archived PDF does not match its sha256 in evidence/index.json")
    if CREATED not in data:
        sys.exit("legalnature_data: archived PDF does not carry the CreationDate the dataVersion names")


def check_rows(rows: list[list[str]], headings: dict[str, str]) -> None:
    """Fail unless the rows are the 92 codes, unique, ascending, and the headings name the five categories."""
    codes = [r[0] for r in rows]
    if len(rows) != EXPECTED_CODES:
        sys.exit(f"legalnature_data: {len(rows)} code rows, expected {EXPECTED_CODES}")
    if len(set(codes)) != len(codes) or codes != sorted(codes):
        sys.exit("legalnature_data: codes are not unique and ascending")
    if sorted(headings) != ["1", "2", "3", "4", "5"]:
        sys.exit(f"legalnature_data: category headings are {sorted(headings)}, expected 1 to 5")
    contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    if contract["data"]["categories"]["values"] != headings:
        sys.exit("legalnature_data: contract data.categories does not equal the category headings of the source")


def build() -> str:
    """Return the text of spec/data/legalNature.json built from the archived text."""
    rows, headings = read_source()
    check_rows(rows, headings)
    lines = [json.dumps(r, ensure_ascii=False) for r in rows]
    head = json.dumps(HEAD, ensure_ascii=False, indent=2)[:-2]  # drop the closing brace
    return head + ',\n  "rows": [\n    ' + ",\n    ".join(lines) + "\n  ]\n}\n"


def main() -> None:
    """Write the table with --write, or check that it equals the build from the archived text."""
    check_archive()
    text = build()
    counts = Counter(r[2] for r in read_source()[0])
    summary = ", ".join(f"{k}: {counts[k]}" for k in sorted(counts))
    if "--write" in sys.argv:
        OUT.write_bytes(text.encode("utf-8"))
        sys.stdout.write(f"wrote {OUT.relative_to(ROOT)} ({EXPECTED_CODES} rows; by category {summary})\n")
        return
    if not OUT.exists() or OUT.read_bytes() != text.encode("utf-8"):
        sys.exit("legalnature_data: spec/data/legalNature.json does not equal the archived text; run --write")
    sys.stdout.write(f"legalnature_data: spec/data/legalNature.json equals the archived text ({summary})\n")


if __name__ == "__main__":
    main()
