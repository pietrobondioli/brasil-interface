"""Build spec/data/serviceItem.json from the archived LC 116/2003 list, or check that it still matches.

Usage: python3 -I spec/tools/service_item_data.py [--write | --check]

The archive is spec/evidence/lc-116-2003.txt (the Planalto consolidated text, read 2026-12-20; its PDF-free
original is lc-116-2003.html, and index.json gives its sha256). The list is the block after "Lista de serviços anexa".
It has 213 subitem rows. A row is used when it has a wording and is the last printed row of its code (rule
serviceItem.R3, DEC-130). Rows out, with a reason: a row printed before the LC 157/2016 wording of the same code, and
a vetoed subitem (no wording, DEC-230). spec/data/serviceItem.changes.md lists every row out.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Final

ROOT: Final = Path(__file__).resolve().parents[2]
INDEX: Final = ROOT / "spec/evidence/index.json"
SOURCE_ID: Final = "lc-116-2003"
OUT_TABLE: Final = ROOT / "spec/data/serviceItem.json"
OUT_CHANGES: Final = ROOT / "spec/data/serviceItem.changes.md"
DATA_VERSION: Final = "2003-08-01"
LICENCE: Final = (
    "Lei Complementar 116/2003, ato oficial: sem proteção de direito autoral (Lei 9.610/1998, art. 8, IV; DEC-133). "
    "Nenhuma licença declarada no texto arquivado, que diz não substituir o publicado no DOU."
)
HEADER: Final = re.compile(r"^\s*(\d{1,2})\.(\d{2})\s*[\u2013-]\s*(.*?)\s*$")
ITEM_HEADING: Final = re.compile(r"^\s*\d{1,2}\s*[\u2013-]\s")
ANNOTATION: Final = re.compile(r"\((?:Redação dada|Incluíd[oa]|Vide|Vigência|Revogad[oa]|Acrescid[oa])[^()]*\)")
VETOED: Final = "(VETADO)"
EXPECTED_ROWS: Final = 213
EXPECTED_USED: Final = 200

Row = tuple[str, str]


def archive_text() -> str:
    """Return the archived text, after checking the original HTML against its sha256 in the index."""
    entries: list[dict[str, object]] = json.loads(INDEX.read_text(encoding="utf-8"))["sources"]
    entry = next(e for e in entries if e["id"] == SOURCE_ID)
    parts = entry["parts"]
    if not isinstance(parts, list) or not isinstance(parts[0], dict):
        sys.exit("service_item_data: index entry of lc-116-2003 has no parts")
    original = (ROOT / "spec/evidence" / f"{SOURCE_ID}.html").read_bytes()
    if hashlib.sha256(original).hexdigest() != parts[0]["sha256"]:
        sys.exit("service_item_data: lc-116-2003.html does not match its sha256 in evidence/index.json")
    return (ROOT / "spec/evidence" / f"{SOURCE_ID}.txt").read_bytes().decode("utf-8")


def norm(text: str) -> str:
    """Collapse runs of whitespace."""
    return re.sub(r"\s+", " ", text).strip()


def read_list(text: str) -> list[tuple[str, str]]:
    """Return every subitem row of the list as (code, raw wording) in file order, annotations not yet removed.

    A wording that runs on to the next line is joined. A hyphen printed at a line break is joined without a space.
    """
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("Lista de serviços anexa"))
    rows: list[list[str]] = []
    open_row = False
    for line in lines[start:]:
        if line.strip() == "*":
            break
        if not line.strip():
            continue
        match = HEADER.match(line)
        if match:
            rows.append([f"{int(match.group(1))}.{match.group(2)}", match.group(3)])
            open_row = True
        elif ITEM_HEADING.match(line):
            open_row = False
        elif open_row:
            joiner = "" if rows[-1][1].endswith("-") else " "
            rows[-1][1] = f"{rows[-1][1]}{joiner}{line.strip()}"
        else:
            open_row = False
    return [(code, wording) for code, wording in rows]


def clean(wording: str) -> str:
    """Return the wording with the amendment notes taken out."""
    return norm(ANNOTATION.sub("", wording))


def build() -> tuple[str, str, list[Row]]:
    """Return the table text, the change list text, and the rows used."""
    text = archive_text()
    raw = read_list(text)
    if len(raw) != EXPECTED_ROWS:
        sys.exit(f"service_item_data: expected {EXPECTED_ROWS} subitem rows, read {len(raw)}")
    last: dict[str, int] = {}
    for index, (code, _) in enumerate(raw):
        last[code] = index
    out: list[tuple[str, str, str]] = []
    used: list[Row] = []
    for index, (code, wording) in enumerate(raw):
        description = clean(wording)
        if index != last[code]:
            out.append(
                (code, description, "redação anterior: a mesma subposição aparece de novo com a redação da LC 157/2016")
            )
        elif description == VETOED:
            out.append((code, description, "vetado: sem redação (DEC-230)"))
        else:
            used.append((code, description))
    if len(used) != EXPECTED_USED:
        sys.exit(f"service_item_data: expected {EXPECTED_USED} used rows, got {len(used)}")
    for code, _ in used:
        if not re.fullmatch(r"(?:[1-9]|[1-3]\d|40)\.\d{2}", code):
            sys.exit(f"service_item_data: {code} is not an item.subitem code")

    head = {
        "id": "data.serviceItem",
        "dataVersion": DATA_VERSION,
        "sources": [
            {
                "id": SOURCE_ID,
                "locator": "lista anexa: subitens `N.NN` (itens 1 a 40); 213 linhas; a última linha impressa de cada "
                "código, com a redação da LC 157/2016 onde o texto imprime as duas; vetados fora (DEC-230)",
            }
        ],
        "licence": LICENCE,
        "copyDuty": {
            "needs": "none",
            "reason": (
                "Lei Complementar 116/2003, an official act. Lei 9.610/1998, art. 8 IV, excludes it from "
                "copyright (DEC-133)."
            ),
        },
        "rule": "serviceItem.R2",
        "columns": ["code", "description"],
    }
    lines = [json.dumps([code, description], ensure_ascii=False) for code, description in used]
    table = json.dumps(head, ensure_ascii=False, indent=2)[:-2]  # drop the closing brace
    table_text = table + ',\n  "rows": [\n    ' + ",\n    ".join(lines) + "\n  ]\n}\n"

    changes = [
        "# Lista de serviços (LC 116/2003): linhas fora da tabela",
        "",
        (
            f"Fonte: `{SOURCE_ID}` (texto consolidado do Planalto, `spec/evidence/{SOURCE_ID}.txt`). "
            "Gerado por `spec/tools/service_item_data.py`. Não editar à mão."
        ),
        "",
        f"- Linhas de subitem na lista: {len(raw)}; códigos distintos: {len(last)}.",
        f"- Linhas usadas (um registro por código com redação): {len(used)}.",
        f"- Linhas fora: {len(out)}.",
        "",
        "| Código | Motivo | Texto da linha |",
        "|---|---|---|",
        *[f"| {code} | {reason} | {description} |" for code, description, reason in out],
        "",
    ]
    return table_text, "\n".join(changes), used


def check_second_reading(rows: list[Row]) -> None:
    """Fail unless each used wording is the whole text of its code's last printed paragraph.

    The paragraph is the lines from the code to the next blank line. The archive is read by blank lines here, not by
    read_list's joins, so a wording that runs into a heading or into the next row fails.
    """
    lines = archive_text().splitlines()
    begin = next(i for i, line in enumerate(lines) if line.startswith("Lista de serviços anexa"))
    last: dict[str, tuple[int, str]] = {}
    for index in range(begin, len(lines)):
        match = HEADER.match(lines[index])
        if match:
            last[f"{int(match.group(1))}.{match.group(2)}"] = (index, match.group(3))
    for code, description in rows:
        index, first_line = last[code]
        paragraph = [first_line]
        for line in lines[index + 1 :]:
            if not line.strip():
                break
            paragraph.append(line.strip())
        wording = re.sub(r"\s+", "", ANNOTATION.sub("", " ".join(paragraph)))
        if wording != re.sub(r"\s+", "", description):
            sys.exit(f'service_item_data: {code} "{description[:40]}" is not the text of its paragraph in the archive')


def main() -> None:
    """Write the table and its change list with --write, or check that both equal the archive."""
    table_text, changes_text, rows = build()
    check_second_reading(rows)
    if "--write" in sys.argv:
        OUT_TABLE.write_bytes(table_text.encode("utf-8"))
        OUT_CHANGES.write_bytes(changes_text.encode("utf-8"))
        sys.stdout.write(f"wrote {OUT_TABLE.relative_to(ROOT)} and {OUT_CHANGES.relative_to(ROOT)}\n")
        return
    if OUT_TABLE.read_bytes() != table_text.encode("utf-8") or OUT_CHANGES.read_bytes() != changes_text.encode("utf-8"):
        sys.exit(
            "service_item_data: spec/data/serviceItem.json or its change list does not equal the archive; run --write"
        )
    sys.stdout.write(f"service_item_data: spec/data/serviceItem.json equals the archive ({EXPECTED_USED} used)\n")


if __name__ == "__main__":
    main()
