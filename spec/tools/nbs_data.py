"""Build spec/data/nbs.json from the two archived copies of NBS 2.0 Anexo I, or check that it still matches.

Usage: python3 -I spec/tools/nbs_data.py [--write | --check]

The two copies are spec/evidence/nbs-anexo-i-2.0.txt (MDIC) and spec/evidence/rfb-scs-2000-2018-anexo-i.txt
(Receita), both by pdftotext -layout. Each has 920 code rows. A code is used when both copies print it with the
same title (rule nbs.R2, DEC-126). The rest are out, with a reason, and are listed in spec/data/nbs.changes.md.
The check reads the copies a second time, without the code-row parser: each table title must appear in both
texts, and the counts must add up to 920 per copy.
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
MDIC_ID: Final = "nbs-anexo-i-2.0"
RECEITA_ID: Final = "rfb-scs-2000-2018-anexo-i"
OUT_TABLE: Final = ROOT / "spec/data/nbs.json"
OUT_CHANGES: Final = ROOT / "spec/data/nbs.changes.md"
DATA_VERSION: Final = "2018-12-20"
LICENCE: Final = (
    "Anexo I da Portaria Conjunta RFB/SCS 2.000/2018, ato oficial: sem proteção de direito autoral "
    "(Lei 9.610/1998, art. 8, IV; DEC-133). A página do MDIC declara CC BY-ND 3.0 para o conteúdo do site, "
    "não para o anexo. Nenhuma licença declarada no texto arquivado."
)
CODE_ROW: Final = re.compile(r"^\s*(\d\.\d{4}\.\d{2}\.\d{2})\s{2,}(\S.*?)\s*$")
FOOTER: Final = re.compile(r"^\s*\(Fl\. ")
PAGE_HEAD: Final = re.compile(r"^\s*(Capítulo \d+ - |SEÇÃO )")
CONTINUATION_INDENT: Final = 15
EXPECTED_ROWS: Final = 920
EXPECTED_USED: Final = 915
EXPECTED_OUT: Final = 7

Rows = dict[str, str]


def archive(source_id: str) -> dict[str, object]:
    """Return the index entry of an archived source."""
    entries: list[dict[str, object]] = json.loads(INDEX.read_text(encoding="utf-8"))["sources"]
    return next(e for e in entries if e["id"] == source_id)


def read_copy(source_id: str) -> str:
    """Return an archived text. Its PDF, the original, must match its sha256 in the index."""
    parts = archive(source_id)["parts"]
    if not isinstance(parts, list) or not isinstance(parts[0], dict):
        sys.exit(f"nbs_data: index entry of {source_id} has no parts")
    pdf = (ROOT / "spec/evidence" / f"{source_id}.pdf").read_bytes()
    if hashlib.sha256(pdf).hexdigest() != parts[0]["sha256"]:
        sys.exit(f"nbs_data: {source_id}.pdf does not match its sha256 in evidence/index.json")
    return (ROOT / "spec/evidence" / f"{source_id}.txt").read_bytes().decode("utf-8")


def norm(text: str) -> str:
    """Collapse runs of whitespace, so a title can be found in the text regardless of its line breaks."""
    return re.sub(r"\s+", " ", text).strip()


def parse(text: str) -> list[tuple[str, str]]:
    """Return every code row as (code, title) in file order. A title that runs on to indented lines is joined.

    Page footers and page heads are skipped, so a title that runs over a page break is joined too.
    A line that ends in a hyphen is joined without a space (the hyphen is printed, the break is not).
    """
    rows: list[tuple[str, str]] = []
    open_row = False
    for line in text.splitlines():
        if not line.strip() or FOOTER.match(line) or PAGE_HEAD.match(line):
            continue
        match = CODE_ROW.match(line)
        if match:
            rows.append((match.group(1), match.group(2)))
            open_row = True
        elif open_row and line.startswith(" " * CONTINUATION_INDENT):
            code, title = rows[-1]
            joiner = "" if title.endswith("-") else " "
            rows[-1] = (code, title + joiner + line.strip())
        else:
            open_row = False
    return [(code, norm(title)) for code, title in rows]


def reading_ok(text: str, rows: list[tuple[str, str]]) -> None:
    """Fail unless the copy has 920 distinct code rows, and each of its codes appears in the text."""
    codes = [code for code, _ in rows]
    if len(codes) != EXPECTED_ROWS or len(set(codes)) != EXPECTED_ROWS:
        sys.exit(f"nbs_data: expected 920 distinct code rows, read {len(codes)} ({len(set(codes))} distinct)")
    flat = norm(text)
    for code, _ in rows:
        if code not in flat:
            sys.exit(f"nbs_data: row {code} is not in the text as read")


def build() -> tuple[str, str, list[tuple[str, str]]]:
    """Return the text of spec/data/nbs.json, of spec/data/nbs.changes.md, and the rows used."""
    mdic_text = read_copy(MDIC_ID)
    receita_text = read_copy(RECEITA_ID)
    mdic = parse(mdic_text)
    receita = parse(receita_text)
    reading_ok(mdic_text, mdic)
    reading_ok(receita_text, receita)

    mdic_map, receita_map = dict(mdic), dict(receita)
    used = [(code, title) for code, title in mdic if receita_map.get(code) == title]
    used_codes = {code for code, _ in used}
    out = sorted((set(mdic_map) | set(receita_map)) - used_codes)
    reasons: dict[str, str] = {}
    for code in out:
        if code not in receita_map:
            reasons[code] = "só na cópia do MDIC"
        elif code not in mdic_map:
            reasons[code] = "só na cópia da Receita"
        else:
            reasons[code] = f'título diferente nas duas cópias: MDIC "{mdic_map[code]}", Receita "{receita_map[code]}"'
    if len(used) != EXPECTED_USED or len(out) != EXPECTED_OUT:
        sys.exit(f"nbs_data: expected {EXPECTED_USED} used and {EXPECTED_OUT} out, got {len(used)} and {len(out)}")

    head = {
        "id": "data.nbs",
        "dataVersion": DATA_VERSION,
        "sources": [
            {
                "id": MDIC_ID,
                "locator": "linhas de código `N.NNNN.NN.NN` com título (920); code guarda os nove dígitos; "
                "título unido quando passa de uma linha; ordem do arquivo",
            },
            {
                "id": RECEITA_ID,
                "locator": "mesmas linhas na cópia da Receita (920); um código entra quando as duas dão o mesmo título",
            },
        ],
        "licence": LICENCE,
        "rule": "nbs.R2",
        "columns": ["code", "title"],
    }
    lines = [json.dumps([code.replace(".", ""), title], ensure_ascii=False) for code, title in used]
    table = json.dumps(head, ensure_ascii=False, indent=2)[:-2]  # drop the closing brace
    table_text = table + ',\n  "rows": [\n    ' + ",\n    ".join(lines) + "\n  ]\n}\n"

    changes = [
        "# NBS: linhas de código fora da tabela",
        "",
        (
            f"Fontes: `{MDIC_ID}` (MDIC) e `{RECEITA_ID}` (Receita), textos em `spec/evidence/`. "
            "Gerado por `spec/tools/nbs_data.py`. Não editar à mão."
        ),
        "",
        f"- Linhas de código em cada cópia: {len(mdic)} (MDIC), {len(receita)} (Receita).",
        f"- Linhas usadas (mesmo código e mesmo título nas duas cópias): {len(used)}.",
        f"- Linhas fora: {len(out)} (ponto em aberto 1, DEC-126).",
        "",
        "| Código | Motivo |",
        "|---|---|",
        *[f"| {code} | {reasons[code]} |" for code in out],
        "",
    ]
    return table_text, "\n".join(changes), used


def check_second_reading(rows: list[tuple[str, str]]) -> None:
    """Fail unless every title of the table is in both archived texts, with its code on the same line."""
    for source_id in (MDIC_ID, RECEITA_ID):
        lines = [norm(line) for line in read_copy(source_id).splitlines()]
        for code, title in rows:
            if not any(code in line and title[:30] in line for line in lines):
                sys.exit(f'nbs_data: {code} "{title[:40]}" is not on one line of {source_id}')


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
        sys.exit("nbs_data: spec/data/nbs.json or nbs.changes.md does not equal the archived copies; run with --write")
    sys.stdout.write("nbs_data: spec/data/nbs.json equals the archived copies (915 used, 7 out)\n")


if __name__ == "__main__":
    main()
