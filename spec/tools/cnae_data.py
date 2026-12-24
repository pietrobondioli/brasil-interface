"""Build spec/data/cnae.json from the archived IBGE CNAE list, or check that it still matches.

Usage: python3 -I spec/tools/cnae_data.py [--write | --check]

The source is spec/evidence/ibge-cnae-api.json: the 1,332 subclass records served on 2026-12-20. The table keeps
the code and the `descricao` text of each record as served (cnae.R4), sorted by code. Every other field of a record
is out: the rules do not use it.

The book (spec/evidence/ibge-cnae-v23-livro.txt) is the second reading. Every record's code must be printed in the
book, and the book must print no other subclass code than the eight OUT codes below, which are version 2.2 codes
that the 2.3 list does not have. The counts are checked against the records; the book's own group and class totals
differ from its subclass list, and that is an open point (spec/decisions/source-gaps/cnae.md), not a check here.
"""

import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any, Final

ROOT: Final = Path(__file__).resolve().parents[2]
API: Final = ROOT / "spec/evidence/ibge-cnae-api.json"
BOOK: Final = ROOT / "spec/evidence/ibge-cnae-v23-livro.txt"
INDEX: Final = ROOT / "spec/evidence/index.json"
OUT: Final = ROOT / "spec/data/cnae.json"
API_ID: Final = "ibge-cnae-api"
COUNTS: Final = {"secoes": 21, "divisoes": 87, "grupos": 283, "classes": 671, "subclasses": 1332}
OUT_CODES: Final = (
    "1610201",
    "1610202",
    "1822900",
    "4541205",
    "4713001",
    "4713003",
    "5611202",
    "9609201",
)  # version 2.2 codes, printed in the book's correspondence tables 4.1 and 4.2, not in the 2.3 list
HEAD: Final = {
    "id": "data.cnae",
    "dataVersion": "2018-11-20",
    "sources": [
        {
            "id": API_ID,
            "locator": "campos id e descricao de cada um dos 1.332 registros (cnae/subclasses, lido em 2026-12-20)",
        },
        {
            "id": "ibge-cnae-v23-livro",
            "locator": "seção 2.2: confere cada código e 1.332 códigos; 8 códigos da versão 2.2 ficam fora "
            "(tabelas 4.1 e 4.2, spec/decisions/source-gaps/cnae.md)",
        },
    ],
    "licence": "no licence stated in the archived copy (DEC-133)",
    "copyDuty": {
        "needs": "credit",
        "reason": (
            "IBGE/CONCLA book and API, with no licence stated. Attribution to IBGE on the basis of "
            "Decreto 8.777/2016 is in the root NOTICE (DEC-214)."
        ),
    },
    "rule": "cnae.R2",
    "columns": ["code", "description"],
}
CODE_RE: Final = re.compile(r"[0-9]{7}")
PRINTED_RE: Final = re.compile(r"^\s*([0-9]{4})-([0-9])/([0-9]{2})\s+\S", re.MULTILINE)


def archived_api() -> list[dict[str, Any]]:
    """Return the records of the archived API list, after checking them against their sha256 in the index."""
    entries: list[dict[str, Any]] = json.loads(INDEX.read_text(encoding="utf-8"))["sources"]
    entry = next(e for e in entries if e["id"] == API_ID)
    if hashlib.sha256(API.read_bytes()).hexdigest() != entry["parts"][0]["sha256"]:
        sys.exit("cnae_data: ibge-cnae-api.json does not match its sha256 in evidence/index.json")
    records: list[dict[str, Any]] = json.loads(API.read_text(encoding="utf-8"))
    return records


def check_records(records: list[dict[str, Any]]) -> list[tuple[str, str]]:
    """Return the (code, descricao) rows, after checking the shape, the hierarchy and the counts."""
    if len(records) != COUNTS["subclasses"]:
        sys.exit(f"cnae_data: {len(records)} records, expected {COUNTS['subclasses']}")
    codes = [r["id"] for r in records]
    if len(set(codes)) != len(codes) or not all(CODE_RE.fullmatch(c) for c in codes):
        sys.exit("cnae_data: a code is not seven ASCII digits, or a code repeats")
    for r in records:
        text, c = r["descricao"], r["classe"]
        if not isinstance(text, str) or not text or any(ch < " " for ch in text):
            sys.exit(f"cnae_data: descricao of {r['id']} is not text as served")
        if r["id"][:5] != c["id"] or r["id"][:3] != c["grupo"]["id"] or r["id"][:2] != c["grupo"]["divisao"]["id"]:
            sys.exit(f"cnae_data: {r['id']} is not under its class, group and division")
    counts = {
        "secoes": {r["classe"]["grupo"]["divisao"]["secao"]["id"] for r in records},
        "divisoes": {r["classe"]["grupo"]["divisao"]["id"] for r in records},
        "grupos": {r["classe"]["grupo"]["id"] for r in records},
        "classes": {r["classe"]["id"] for r in records},
    }
    for name, ids in counts.items():
        if len(ids) != COUNTS[name]:
            sys.exit(f"cnae_data: {len(ids)} {name} in the records, expected {COUNTS[name]}")
    return sorted((r["id"], r["descricao"]) for r in records)


def check_book(codes: set[str]) -> None:
    """Fail unless the book prints every record's code and no other code but the OUT ones."""
    printed = {f"{a}{b}{c}" for a, b, c in PRINTED_RE.findall(BOOK.read_text(encoding="utf-8"))}
    if not codes <= printed:
        sys.exit(f"cnae_data: codes not printed in the book: {sorted(codes - printed)[:5]}")
    if printed - codes != set(OUT_CODES):
        sys.exit(
            f"cnae_data: the book prints other codes than the OUT list: {sorted(printed - codes - set(OUT_CODES))}"
        )


def build() -> str:
    """Return the text of spec/data/cnae.json built from the archived list."""
    rows = check_records(archived_api())
    check_book({code for code, _ in rows})
    lines = [json.dumps([code, text], ensure_ascii=False) for code, text in rows]
    head = json.dumps(HEAD, ensure_ascii=False, indent=2)[:-2]  # drop the closing brace
    return head + ',\n  "rows": [\n    ' + ",\n    ".join(lines) + "\n  ]\n}\n"


def main() -> None:
    """Write the table with --write, or check that it equals the archive (the default)."""
    text = build()
    if "--write" in sys.argv:
        OUT.write_bytes(text.encode("utf-8"))
        sys.stdout.write(f"wrote {OUT.relative_to(ROOT)}\n")
        return
    if not OUT.exists() or OUT.read_bytes() != text.encode("utf-8"):
        sys.exit(
            "cnae_data: spec/data/cnae.json does not equal the archive; run with --write after a deliberate change"
        )
    sys.stdout.write("cnae_data: spec/data/cnae.json equals the archived list\n")


if __name__ == "__main__":
    main()
