"""Build the cClassTrib and CST IBS/CBS tables from the archived SVRS page, or check that they still match.

Usage: python3 -I spec/tools/classtrib_data.py [--write | --check]

The archived page is spec/evidence/svrs-cclasstrib.html, and spec/evidence/svrs-cclasstrib.txt is its text.
Both are checked against their sha256 in spec/evidence/index.json. The text is read in two ways: by the
section headings (the tables), and by a search of every line (the second reading). The page also embeds the
same tables as JSON (`var dadosOriginais`), which carries the validity dates. The three readings must agree.

It writes spec/data/classTrib.json (173 codes, rule classTrib.R2) and spec/data/cstIbsCbs.json (18 codes,
rule cstIbsCbs.R2). Every cClassTrib code must start with a CST code of the table (classTrib.R1, DEC-129).
Descriptions are kept as printed. A CST code has no printed separator, so none is kept either. Each row keeps
its validity: validFrom (DthIniVig) and validUntil (DthFimVig, null while the row is in force), DEC-245.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any, Final

ROOT: Final = Path(__file__).resolve().parents[2]
INDEX: Final = ROOT / "spec/evidence/index.json"
SOURCE_ID: Final = "svrs-cclasstrib"
HTML: Final = ROOT / "spec/evidence/svrs-cclasstrib.html"
TEXT: Final = ROOT / "spec/evidence/svrs-cclasstrib.txt"
OUT_CLASS: Final = ROOT / "spec/data/classTrib.json"
OUT_CST: Final = ROOT / "spec/data/cstIbsCbs.json"
AS_OF: Final = "2026-12-20"  # the snapshot date: the page states no version or date (DEC-132)
LICENCE: Final = "No licence stated on the page (DEC-133). Bundled as the code table of the page."
CLASS_RE: Final = re.compile(r"^(\d{6}) - (.+)$")
CST_RE: Final = re.compile(r"^(\d{3}) - (.+)$")
DATE_RE: Final = re.compile(r"^(\d{4}-\d{2}-\d{2})T\d{2}:\d{2}:\d{2}(\.\d+)?$")
JSON_START: Final = "var dadosOriginais = "
CLASS_COUNT: Final = 173
CST_COUNT: Final = 18


def entry() -> dict[str, object]:
    """Return the index entry of the archived page."""
    entries: list[dict[str, object]] = json.loads(INDEX.read_text(encoding="utf-8"))["sources"]
    return next(e for e in entries if e["id"] == SOURCE_ID)


def check_archive() -> tuple[str, str]:
    """Return the html and the text of the archive, after checking the html against its sha256 in the index."""
    parts = entry()["parts"]
    raw = HTML.read_bytes()
    if not isinstance(parts, list) or hashlib.sha256(raw).hexdigest() != parts[0]["sha256"]:
        sys.exit("classtrib_data: svrs-cclasstrib.html does not match its sha256 in evidence/index.json")
    return raw.decode("utf-8"), TEXT.read_text(encoding="utf-8")


def section(lines: list[str], start: str, end: str) -> list[str]:
    """Return the lines between a heading and the next line that starts with `end`."""
    i = lines.index(start)
    j = next(k for k in range(i + 1, len(lines)) if lines[k].startswith(end))
    return lines[i + 1 : j]


def read_tables(text: str) -> tuple[list[list[str]], list[list[str]]]:
    """Return the cClassTrib rows [code, description, cst] and the CST rows [code, description]."""
    lines = text.split("\n")
    cst_lines = section(lines, "Código de Situação Tributária:", "Descrição do Código de Situação Tributária")
    class_lines = section(lines, "Código de Classificação Tributária:", "Descrição Reduzida do Código")
    cst = [m.groups() for line in cst_lines if (m := CST_RE.match(line))]
    classes = [m.groups() for line in class_lines if (m := CLASS_RE.match(line))]
    return [[c, d, c[:3]] for c, d in classes], [list(r) for r in cst]


def second_reading(text: str) -> tuple[list[list[str]], list[list[str]]]:
    """Return the same rows, found by a search of every line, with no section headings."""
    classes = [list(m.groups()) for m in map(CLASS_RE.match, text.split("\n")) if m]
    cst = [list(m.groups()) for m in map(CST_RE.match, text.split("\n")) if m]
    return [[c, d, c[:3]] for c, d in classes], cst


def day(value: object) -> str | None:
    """Return the day of a page date (`YYYY-MM-DDTHH:MM:SS`) as YYYY-MM-DD, or None for null. The time is not kept."""
    if value is None:
        return None
    match = DATE_RE.match(value) if isinstance(value, str) else None
    if match is None:
        sys.exit(f"classtrib_data: a page date is not a date and time: {value!r}")
    return match.group(1)


def json_readings(html: str) -> tuple[list[list[Any]], list[list[Any]]]:
    """Return the cClassTrib rows and the CST rows, as the page's JSON gives them.

    The cClassTrib rows are [code, description, cst, validFrom, validUntil], the description being the page's
    NomeReduzido, the name the text lists; the CST rows are [code, description, validFrom, validUntil].
    """
    start = html.index(JSON_START) + len(JSON_START)
    csts: list[dict[str, Any]]
    csts, _ = json.JSONDecoder().raw_decode(html, start)
    classes: list[list[Any]] = []
    cst_rows: list[list[Any]] = []
    for cst in csts:
        cst_rows.append([cst["Cst"], cst["NomeCst"], day(cst["DthIniVig"]), day(cst["DthFimVig"])])
        classes.extend(
            [
                c["CodClassTrib"],
                " ".join(c["NomeReduzido"].split()),
                cst["Cst"],
                day(c["DthIniVig"]),
                day(c["DthFimVig"]),
            ]
            for c in cst["ClassificacoesTributarias"]
        )
    return classes, cst_rows


def check_rows(classes: list[list[str]], cst: list[list[str]]) -> None:
    """Fail when the table is not consistent: counts, duplicates, and the CST link (classTrib.R1)."""
    cst_codes = {c for c, _ in cst}
    if len(classes) != CLASS_COUNT or len(cst) != CST_COUNT:
        sys.exit(
            f"classtrib_data: {len(classes)} cClassTrib and {len(cst)} CST rows, expected {CLASS_COUNT} and {CST_COUNT}"
        )
    codes = [c for c, _, _ in classes]
    if len(set(codes)) != len(codes) or len(cst_codes) != len(cst):
        sys.exit("classtrib_data: a code appears twice")
    if missing := sorted({s for _, _, s in classes} - cst_codes):
        sys.exit(f"classtrib_data: cClassTrib codes start with no CST code of the table: {missing}")
    if unused := sorted(cst_codes - {s for _, _, s in classes}):
        sys.exit(f"classtrib_data: CST codes used by no cClassTrib code: {unused}")


def head(data_id: str, rule: str, columns: list[str], locator: str) -> dict[str, object]:
    """Return the head of a data table, in the house layout."""
    return {
        "id": data_id,
        "dataVersion": AS_OF,
        "sources": [{"id": SOURCE_ID, "locator": locator}],
        "licence": LICENCE,
        "copyDuty": {
            "needs": "credit",
            "reason": (
                "SVRS page (cClassTrib and CST lists). No licence is stated on the page, so the root NOTICE "
                "credits SVRS (DEC-371)."
            ),
        },
        "rule": rule,
        "columns": columns,
    }


def render(table_head: dict[str, object], body: list[list[Any]]) -> str:
    """Return JSON with the head on its own lines and one array per row."""
    lines = [json.dumps(r, ensure_ascii=False) for r in body]
    text = json.dumps(table_head, ensure_ascii=False, indent=2)[:-2]  # drop the closing brace
    return text + ',\n  "rows": [\n    ' + ",\n    ".join(lines) + "\n  ]\n}\n"


def build() -> dict[Path, str]:
    """Return the text of both tables, keyed by output path."""
    html, text = check_archive()
    classes, cst = read_tables(text)
    if (classes, cst) != second_reading(text):
        sys.exit("classtrib_data: the section reading and the line reading disagree")
    check_rows(classes, cst)
    json_classes, json_cst = json_readings(html)
    if sorted(r[:3] for r in json_classes) != sorted(classes):
        sys.exit("classtrib_data: the page's JSON and its text disagree on the cClassTrib codes, names or CSTs")
    if sorted(r[:2] for r in json_cst) != sorted(cst):
        sys.exit("classtrib_data: the page's JSON and its text disagree on the CST rows")
    class_dates = {r[0]: (r[3], r[4]) for r in json_classes}
    cst_dates = {r[0]: (r[2], r[3]) for r in json_cst}
    class_rows = [[c, d, s, *class_dates[c]] for c, d, s in classes]
    cst_rows = [[c, d, *cst_dates[c]] for c, d in cst]
    class_head = head(
        "data.classTrib",
        "classTrib.R2",
        ["code", "description", "cst", "validFrom", "validUntil"],
        "cClassTrib list of the page: 173 rows `NNNNNN - descrição`; cst is the first three digits (classTrib.R1); "
        "validFrom and validUntil are the page's DthIniVig and DthFimVig (DEC-245)",
    )
    cst_head = head(
        "data.cstIbsCbs",
        "cstIbsCbs.R2",
        ["code", "description", "validFrom", "validUntil"],
        "CST list of the page: 18 rows `NNN - descrição`; validFrom and validUntil are DthIniVig and DthFimVig "
        "(DEC-245)",
    )
    return {OUT_CLASS: render(class_head, class_rows), OUT_CST: render(cst_head, cst_rows)}


def main() -> None:
    """Write the tables with --write, or fail with --check when they differ from the build."""
    mode = sys.argv[1] if len(sys.argv) > 1 else "--check"
    if mode not in ("--write", "--check"):
        sys.exit("usage: classtrib_data.py [--write | --check]")
    for path, text in build().items():
        if mode == "--write":
            path.write_text(text, encoding="utf-8")
        elif not path.exists() or path.read_text(encoding="utf-8") != text:
            sys.exit(f"classtrib_data: {path.relative_to(ROOT)} is out of date; run with --write")


if __name__ == "__main__":
    main()
