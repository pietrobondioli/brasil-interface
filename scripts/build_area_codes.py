"""Build spec/data/areaCodes.json from the saved Anatel pgcn.zip (DEC-139, areaCode.R2).

One row per current municipality (VIGENTE = Sim): code (IBGE 7 digits), ddd (CN) and uf (SG_UF).
Rows with VIGENTE = Não are out: they have an end date and are not used by any function (areaCode.R7).

Usage (from the repo root): python3 -I scripts/build_area_codes.py          # write the table
                            python3 -I scripts/build_area_codes.py --check  # rebuild in memory and compare
"""

import csv
import io
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "spec/evidence/anatel-pgcn.zip"
MEMBER = "pgcn/Codigos_Nacionais.csv"
OUT = ROOT / "spec/data/areaCodes.json"
MUNICIPALITIES = ROOT / "spec/data/municipalities.json"
DATA_VERSION = "2026-12-20"  # areaCode.R8: the fetch date, the file has no date of its own
UFS = {
    "AC", "AL", "AM", "AP", "BA", "CE", "DF", "ES", "GO", "MA", "MG", "MS", "MT", "PA", "PB", "PE", "PI", "PR", "RJ",
    "RN", "RO", "RR", "RS", "SC", "SE", "SP", "TO",
}  # fmt: skip
EXPECTED_CURRENT = 5571
EXPECTED_OUT = 14
EXPECTED_DDDS = 67
DDD_DIGITS = 2


def read_text() -> str:
    """Return the CSV member as text, with the BOM removed."""
    with zipfile.ZipFile(SOURCE) as z:
        return z.read(MEMBER).decode("utf-8-sig")


def build(rows: list[dict[str, str]]) -> tuple[list[list[str]], list[dict[str, str]]]:
    """Split the source rows into the used rows (code, ddd, uf) and the out rows, each out row with its reason."""
    used: list[list[str]] = []
    out: list[dict[str, str]] = []
    for r in rows:
        if r["VIGENTE"] == "Sim":
            used.append([r["CO_MUNICIPIO"], r["CN"], r["SG_UF"]])
        else:
            out.append(r)
    used.sort(key=lambda x: x[0])
    return used, out


def second_reading(text: str) -> tuple[int, int, set[str]]:
    """Count the current and the out lines by a plain split, not by csv, and return the current codes."""
    lines = text.splitlines()[1:]
    cells = [line.split(";") for line in lines if line.strip()]
    current = [c for c in cells if c[8] == "Sim"]
    return len(current), len(cells) - len(current), {c[0] for c in current}


def check(used: list[list[str]], out: list[dict[str, str]], raw_count: int) -> list[str]:
    """Return the problems the table has against the counts, the UFs and the municipality table."""
    problems: list[str] = []
    if len(used) != EXPECTED_CURRENT:
        problems.append(f"current rows {len(used)} != {EXPECTED_CURRENT}")
    if len(out) != EXPECTED_OUT:
        problems.append(f"out rows {len(out)} != {EXPECTED_OUT}")
    if len(used) + len(out) != raw_count:
        problems.append("used + out does not add up to the source rows")
    ddds = {r[1] for r in used}
    if len(ddds) != EXPECTED_DDDS:
        problems.append(f"DDD count {len(ddds)} != {EXPECTED_DDDS}")
    if any(len(d) != DDD_DIGITS or not d.isdigit() for d in ddds):
        problems.append("a DDD is not 2 ASCII digits")
    if {r[2] for r in used} - UFS:
        problems.append("a UF is not one of the 27 siglas")
    if len({r[0] for r in used}) != len(used):
        problems.append("a municipality code repeats")
    muni = json.loads(MUNICIPALITIES.read_text())
    table = {row[0]: row[2] for row in muni["rows"]}
    if {r[0] for r in used} != set(table):
        problems.append("the codes differ from data.municipalities")
    elif any(table[r[0]] != r[2] for r in used):
        problems.append("a UF differs from data.municipalities")
    return problems


def render(used: list[list[str]]) -> str:
    """Return the JSON text of the table: a header, then one row per line."""
    head = {
        "id": "data.areaCodes",
        "dataVersion": DATA_VERSION,
        "sources": [
            {
                "id": "anatel-pgcn",
                "locator": "pgcn.zip, file Codigos_Nacionais.csv (archived as spec/evidence/anatel-pgcn.zip): "
                "CO_MUNICIPIO, CN, SG_UF; rows with VIGENTE = Sim only (5,571 of 5,585)",
            }
        ],
        "licence": "Anatel open data (pgcn.zip); no licence is stated in the file",
        "copyDuty": {
            "needs": "credit",
            "reason": (
                "Anatel open data, with no licence in the file. The root NOTICE credits Anatel and names this "
                "table (DEC-250)."
            ),
        },
        "rule": "areaCode.R2",
        "columns": ["code", "ddd", "uf"],
    }
    lines = ["{"]
    for key, value in head.items():
        lines.append(f"  {json.dumps(key)}: {json.dumps(value, ensure_ascii=False)},")
    lines.append('  "rows": [')
    body = [f"    {json.dumps(r, ensure_ascii=False)}" for r in used]
    lines.append(",\n".join(body))
    lines.append("  ]")
    lines.append("}")
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    """Write the table, or with --check, compare the rebuilt text with the file in the repo."""
    text = read_text()
    rows = list(csv.DictReader(io.StringIO(text), delimiter=";"))
    used, out = build(rows)
    problems = check(used, out, len(rows))
    current, dropped, codes = second_reading(text)
    if current != len(used) or dropped != len(out) or codes != {r[0] for r in used}:
        problems.append("the second reading of the source disagrees with the csv reading")
    if problems:
        sys.stderr.write("areaCodes: " + "; ".join(problems) + "\n")
        return 1
    rendered = render(used)
    if "--check" in argv:
        if OUT.read_text() != rendered:
            sys.stdout.write(
                "areaCodes: spec/data/areaCodes.json is stale: run python3 -I scripts/build_area_codes.py\n"
            )
            return 1
        sys.stdout.write(f"areaCodes: ok, {len(used)} used, {len(out)} out\n")
        return 0
    OUT.write_text(rendered)
    sys.stdout.write(f"areaCodes: wrote {len(used)} used rows, {len(out)} out\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
