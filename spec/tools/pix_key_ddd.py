"""Build spec/data/pixKeyAreaCodes.json from the archived Anatel PGCN zip, or check that it still matches.

Usage: python3 -I spec/tools/pix_key_ddd.py [--write | --check]

The archive is spec/evidence/anatel-pgcn.zip, member pgcn/Codigos_Nacionais.csv (UTF-8 with BOM, ';').
It has one row per municipality, and its column CN is the municipality's DDD. The table keeps each distinct
DDD once, in ascending order. A row is used when it is the first to name its DDD, and out otherwise: the
municipality itself is not kept. The table has no dates: without asOf a DDD counts if it was ever in force
(C-SIG-11). The DDD set must equal the phone table in spec/domains/phone/contract.json, which is checked here.
"""

import csv
import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ZIP = ROOT / "spec/evidence/anatel-pgcn.zip"
INDEX = ROOT / "spec/evidence/index.json"
PHONE = ROOT / "spec/domains/phone/contract.json"
OUT = ROOT / "spec/data/pixKeyAreaCodes.json"
MEMBER = "pgcn/Codigos_Nacionais.csv"
COLUMNS = [
    "CO_MUNICIPIO",
    "SG_UF",
    "NO_UF",
    "NO_MUNICIPIO",
    "CN",
    "DT_INICIO_VIGENCIA",
    "DT_FIM_VIGENCIA",
    "DE_ALTERACAO_REGULAMENTAR",
    "VIGENTE",
]
HEAD = {
    "id": "data.pixKeyAreaCodes",
    "dataVersion": "2026-12-20",
    "sources": [
        {
            "id": "anatel-pgcn",
            "locator": "pgcn/Codigos_Nacionais.csv, column CN (DDD): 5,585 municipality rows; "
            "the table keeps each distinct DDD (67) once",
        }
    ],
    "licence": "Anatel open data",
    "copyDuty": {
        "needs": "none",
        "reason": (
            "Anatel open data, from the same archive as areaCodes. The root NOTICE does not name this "
            "table, and no credit is decided. Open for the owner."
        ),
    },
    "rule": "pixKey.R2",
    "columns": ["ddd"],
}


def source_rows() -> list[dict[str, str]]:
    """Return the municipality rows of the archived zip, after checking its sha256 and header."""
    data = ZIP.read_bytes()
    entries = json.loads(INDEX.read_text(encoding="utf-8"))["sources"]
    entry = next(e for e in entries if e["id"] == "anatel-pgcn")
    if hashlib.sha256(data).hexdigest() != entry["parts"][0]["sha256"]:
        sys.exit("pix_key_ddd: archived zip does not match its sha256 in evidence/index.json")
    text = zipfile.ZipFile(io.BytesIO(data)).read(MEMBER).decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(text, newline=""), delimiter=";"))
    if list(rows[0].keys()) != COLUMNS:
        sys.exit(f"pix_key_ddd: header is {list(rows[0].keys())}, expected {COLUMNS}")
    return rows


DDD_DIGITS = 2  # R2: a DDD is two digits


def distinct_ddds(rows: list[dict[str, str]]) -> list[str]:
    """Return the DDDs in ascending order; fail on anything that is not a two-digit DDD (R2 is [1-9]{2})."""
    ddds = {row["CN"] for row in rows}
    for ddd in ddds:
        if len(ddd) != DDD_DIGITS or ddd[0] not in "123456789" or not ddd[1].isdigit() or not ddd.isascii():
            sys.exit(f"pix_key_ddd: {ddd!r} is not a two-digit DDD")
    return sorted(ddds)


def phone_ddds() -> list[str]:
    """Return the DDDs of the phone table, the second reading this build is checked against."""
    values = json.loads(PHONE.read_text(encoding="utf-8"))["data"]["areaCodes"]["values"]
    return sorted(values)


def build() -> str:
    """Return the text of spec/data/pixKeyAreaCodes.json built from the archive."""
    rows = source_rows()
    ddds = distinct_ddds(rows)
    if ddds != phone_ddds():
        sys.exit("pix_key_ddd: the DDDs of the archive differ from the phone table")
    body = [f"    [{json.dumps(ddd)}]" for ddd in ddds]
    head = json.dumps(HEAD, ensure_ascii=False, indent=2)[:-2]  # drop the closing brace
    used = len(ddds)
    sys.stdout.write(f"pix_key_ddd: {len(rows)} source rows, {used} used, {len(rows) - used} out\n")
    return head + ',\n  "rows": [\n' + ",\n".join(body) + "\n  ]\n}\n"


def main() -> None:
    """Write the table with --write, or check that it equals the archive."""
    text = build()
    if "--write" in sys.argv:
        OUT.write_bytes(text.encode("utf-8"))
        sys.stdout.write(f"wrote {OUT.relative_to(ROOT)}\n")
        return
    if OUT.read_bytes() != text.encode("utf-8"):
        sys.exit("pix_key_ddd: spec/data/pixKeyAreaCodes.json does not equal the archive; run with --write")
    sys.stdout.write("pix_key_ddd: spec/data/pixKeyAreaCodes.json equals the archive\n")


if __name__ == "__main__":
    main()
