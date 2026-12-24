"""Build the CEST tables from the archived Convênio ICMS 142/2018, or check that they still match.

Usage: python3 -I spec/tools/cest_data.py [--write | --check]

The table is the text in force on the archive's read date (spec/evidence/index.json, field "fetched").
A later table needs the consolidated text read on that date: put it in the archive, update its index entry,
and run --write. The reading and the status rule (R5) are in cest_source.py.

It writes spec/data/cest.json (items in force, rule cest.R5), spec/data/cestSegments.json (codes of Annex I,
rule cest.R6) and spec/data/cest.changes.md (rows out or changed, typos, and the changes that Convênio ICMS
166/26 makes on 2027-01-01, while the table is still before that date).
"""

from __future__ import annotations

import hashlib
import html
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parent))  # -I leaves the script dir out

import cest_source as src

ROOT: Final = Path(__file__).resolve().parents[2]
INDEX: Final = ROOT / "spec/evidence/index.json"
SOURCE_ID: Final = "conv-icms-142-2018"
COMING_ID: Final = "conv-icms-166-2026"
OUT_ITEMS: Final = ROOT / "spec/data/cest.json"
OUT_SEGMENTS: Final = ROOT / "spec/data/cestSegments.json"
OUT_CHANGES: Final = ROOT / "spec/data/cest.changes.md"
COMING_DATE: Final = date(2027, 1, 1)
COMING_PHRASE: Final = "produzindo efeitos a partir de 1º de janeiro de 2027"
LICENCE: Final = (
    "Anexos do Convênio ICMS 142/2018, ato oficial do CONFAZ: sem proteção de direito autoral "
    "(Lei 9.610/1998, art. 8, IV). Nenhuma licença declarada no site do CONFAZ."
)
NCM_CODE_RE: Final = re.compile(r"^\d{4}(\.\d{2}(\.\d{2})?)?$")
GLUED_ENTRY_RE: Final = re.compile(r"\d{4}(?:\.\d{1,2}){0,2},?")


def archive(source_id: str) -> dict[str, Any]:
    """Return the index entry of an archived source."""
    entries: list[dict[str, Any]] = json.loads(INDEX.read_text(encoding="utf-8"))["sources"]
    return next(e for e in entries if e["id"] == source_id)


AS_OF: Final = date.fromisoformat(archive(SOURCE_ID)["fetched"])


def read_archive(source_id: str) -> str:
    """Return an archived HTML source, after checking it against its sha256 in the index."""
    data = (ROOT / "spec/evidence" / f"{source_id}.html").read_bytes()
    if hashlib.sha256(data).hexdigest() != archive(source_id)["parts"][0]["sha256"]:
        sys.exit(f"cest_data: {source_id}.html does not match its sha256 in evidence/index.json")
    return data.decode("utf-8", errors="replace")


def head(data_id: str, rule: str, columns: list[str], locator: str) -> dict[str, object]:
    """Return the head of a data table."""
    return {
        "id": data_id,
        "dataVersion": AS_OF.isoformat(),
        "sources": [{"id": SOURCE_ID, "locator": locator}],
        "licence": LICENCE,
        "copyDuty": {
            "needs": "none",
            "reason": (
                "Annex of an official act, Convênio ICMS 142/2018. Lei 9.610/1998, art. 8 IV, excludes it "
                "from copyright (DEC-156). The licence field itself credits CONFAZ."
            ),
        },
        "rule": rule,
        "columns": columns,
    }


def render(table_head: dict[str, object], body: list[list[object]]) -> str:
    """Return JSON in the house layout: the head on its own lines, one array per row."""
    lines = [json.dumps(r, ensure_ascii=False) for r in body]
    text = json.dumps(table_head, ensure_ascii=False, indent=2)[:-2]  # drop the closing brace
    return text + ',\n  "rows": [\n    ' + ",\n    ".join(lines) + "\n  ]\n}\n"


def changes_md(reading: src.Reading, coming: list[src.Row]) -> str:
    """Return the changes list: summary, coming changes, typos, NCM texts that are not codes, and changed rows."""
    rows = reading.rows
    in_force = reading.in_force()
    counts = Counter(r.status for r in rows)
    odd_ncm = [r for r in in_force if not r.ncm or not all(NCM_CODE_RE.match(t) for t in r.ncm)]
    vig, fora, rev = counts["vigente"], counts["fora de vigor"], counts["revogado"]
    listed = [r for r in rows if r.status != "vigente" or (r.note and r.note.kind in ("new", "added"))]
    lines = [
        "# CEST: itens fora de vigor, revogados e alterados",
        "",
        f"Fonte: `{SOURCE_ID}` (texto consolidado do CONFAZ, `spec/evidence/{SOURCE_ID}.html`).",
        f"Situação em {AS_OF.strftime('%d/%m/%Y')}, gerada por `spec/tools/cest_data.py`. Não editar à mão.",
        "",
        f"- Linhas com item: {len(rows)} = {vig} vigentes + {fora} fora de vigor + {rev} revogadas.",
        f"- Códigos com item vigente: {len({r.cest for r in in_force})}.",
        f"- Vigentes alterados por nota (Nova redação): {sum(1 for r in in_force if r.note and r.note.kind == 'new')}.",
        f"- Vigentes incluídos por nota (Acrescido): {sum(1 for r in in_force if r.note and r.note.kind == 'added')}.",
        "- Anexo XXIX (retificação, DOU 31.12.18): cinco linhas repetem o texto de 2018 dos itens 6 e 7",
        "  do Anexo XXVII, substituído pelas notas de 150/20. Ficam fora de vigor pela regra R5.",
        "- Não modelado: exceções por estado (Convênio ICMS 107/26, cláusula terceira: operações com São Paulo,",
        "  itens 46.0, 46.1, 47.0, 47.1 e 51.1). A tabela não tem eixo de UF.",
        "",
    ]
    if coming:
        leaving = [r for r in in_force if r.annex == "XIV"]
        old_codes = {r.cest for r in leaving}
        new_codes = {r.cest for r in coming}
        lines += [
            "## Com efeito futuro: Convênio ICMS 166/26",
            "",
            "Publicado no DOU de 09.12.26. A cláusula primeira troca o Anexo XIV inteiro.",
            "A cláusula segunda dá efeitos a partir de 01.01.2027. A tabela fica na data de leitura da fonte",
            "e não inclui estas linhas.",
            f"- Saem: {len(leaving)} linhas, {len(old_codes)} códigos (Anexo XIV em vigor hoje).",
            f"- Entram: {len(coming)} linhas, {len(new_codes)} códigos (fonte `{COMING_ID}`).",
            f"- Códigos que só saem: {', '.join(sorted(old_codes - new_codes)) or 'nenhum'}.",
            f"- Códigos que só entram: {', '.join(sorted(new_codes - old_codes)) or 'nenhum'}.",
            "",
            "| Situação | Item | CEST | NCM | Descrição |",
            "|---|---|---|---|---|",
            *[f"| sai | {r.item} | {r.cest} | {' '.join(r.ncm)} | {r.description} |" for r in leaving],
            *[f"| entra | {r.item} | {r.cest} | {' '.join(r.ncm)} | {r.description} |" for r in coming],
            "",
        ]
    lines += [
        "## Ajustes de leitura e digitação na fonte (todos os encontrados pelos padrões de `cest_source.TYPO_RE`)",
        "",
        *[f"- {t}" for t in reading.typos],
        "",
        "## NCM que não são código, na fonte (texto como está, vigentes)",
        "",
        "A fonte tem NCM truncados (por exemplo `4010.3`), capítulos (`Capítulo 33`), vazios e vírgula final impressa",
        "(`8704.31.30,`).",
        "A tabela guarda o texto como está, sem corrigir.",
        "",
        "| Anexo | Item | CEST | NCM |",
        "|---|---|---|---|",
        *[f"| {r.annex} | {r.item} | {r.cest} | {' '.join(r.ncm) or '(vazio)'} |" for r in odd_ncm],
        "",
        "## Linhas fora de vigor, revogadas e alteradas",
        "",
        "| Anexo | Item | CEST | Situação | Convênio | Data | Texto da nota |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in listed:
        note = r.note
        situation = ("alterado" if note and note.kind == "new" else "incluído") if r.status == "vigente" else r.status
        when = (note.start or note.end) if note else None
        convenio = (note.convenio if note else None) or ""
        lines.append(
            f"| {r.annex} | {r.item} | {r.cest or '(sem CEST)'} | {situation} | {convenio} | "
            f"{when.strftime('%d.%m.%Y') if when else ''} | {note.text if note else ''} |"
        )
    return "\n".join(lines) + "\n"


ROMAN: Final = {"I": 1, "V": 5, "X": 10, "L": 50}


def roman(numeral: str) -> int:
    """Return the value of a Roman numeral of an annex, so that the annexes sort by number."""
    values = [ROMAN[c] for c in numeral]
    return sum(v if v >= nxt else -v for v, nxt in zip(values, [*values[1:], 0], strict=True))


def item_key(item: str) -> tuple[int, ...]:
    """Return the item number as numbers, so that 9.0 comes before 10.0."""
    return tuple(int(part) for part in item.split("."))


def outputs(reading: src.Reading, coming: list[src.Row]) -> dict[Path, str]:
    """Return the text of every generated file, keyed by path."""
    if reading.problems:
        sys.exit("cest_data: the source does not read cleanly:\n  " + "\n  ".join(reading.problems))
    in_order = sorted(reading.in_force(), key=lambda r: (roman(r.annex), item_key(r.item)))  # DEC-156: annex, then item
    items: list[list[object]] = [[r.cest, r.annex, r.item, r.ncm, r.description] for r in in_order]
    segments: list[list[object]] = [list(s) for s in reading.segments]
    items_head = head(
        "data.cest",
        "cest.R5",
        ["CEST", "ANEXO", "ITEM", "NCM", "DESCRICAO"],
        f"Anexos II a XXIX, linhas com CEST vigentes em {AS_OF.isoformat()}; ANEXO é o anexo em que a linha está",
    )
    segments_head = head(
        "data.cestSegments",
        "cest.R6",
        ["CODIGO", "NOME"],
        "Anexo I, coluna CÓDIGO DO SEGMENTO (a coluna ITEM é contador de linha, não o código)",
    )
    return {
        OUT_ITEMS: render(items_head, items),
        OUT_SEGMENTS: render(segments_head, segments),
        OUT_CHANGES: changes_md(reading, coming),
    }


def check_rows(raw: str, in_force: list[src.Row]) -> None:
    """Fail unless each row in force is a table row of the archive. Spaces and markup are ignored."""
    trs = [
        re.sub(r"\s+", "", html.unescape(re.sub(r"<[^>]+>", " ", tr)))
        for tr in re.findall(r"<tr[^>]*>.*?</tr>", raw, flags=re.DOTALL)
    ]
    for row in in_force:
        needle = [re.sub(r"\s+", "", k) for k in (row.cest, row.item, row.description)]
        if not any(all(n in tr for n in needle) for tr in trs):
            sys.exit(f"cest_data: no row of the archive matches {row.annex} {row.item} {row.cest}")


def cuts(text: str) -> list[list[str]]:
    """Return every way to cut text into NCM entries (4 digits, then up to two dotted parts), spaces skipped."""
    if not text:
        return [[]]
    if text[0] == " ":
        return cuts(text[1:])
    found: list[list[str]] = []
    for n in range(1, len(text) + 1):
        if GLUED_ENTRY_RE.fullmatch(text[:n]):
            found += [[text[:n], *rest] for rest in cuts(text[n:])]
    return found


def check_glued(raw: str) -> None:
    """Fail if a run-together NCM cell can be cut into entries in more than one way.

    The build cuts such a cell at the paragraph breaks of the source, so no guess is made. A text that can be cut
    two ways would make the cut depend on that markup alone, and the build stops. A text with no cut (a typo such
    as 008.13) is kept as the source prints it.
    """
    for tr in re.findall(r"<tr[^>]*>.*?</tr>", raw, flags=re.DOTALL):
        for cell in re.findall(r"<td[^>]*>(.*?)</td>", tr, flags=re.DOTALL)[2:-1]:
            paras = [
                src.norm(html.unescape(re.sub(r"<[^>]+>", "", p)))
                for p in re.findall(r"<p[^>]*>(.*?)</p>", cell, flags=re.DOTALL)
            ]
            if len(paras) > 1 and len(cuts("".join(paras))) > 1:
                sys.exit(f"cest_data: the NCM text {''.join(paras)!r} can be cut into entries in more than one way")


def read_coming() -> list[src.Row]:
    """Read the Anexo XIV rows of Convênio ICMS 166/26, after checking that it says when it takes effect."""
    raw = read_archive(COMING_ID)
    if COMING_PHRASE not in src.norm(raw):
        sys.exit("cest_data: Convênio ICMS 166/26 does not say it takes effect on 1 January 2027")
    rows = src.read_coming(raw)
    if len(rows) != len(src.CEST_CELL_RE.findall(raw)):
        sys.exit("cest_data: a CEST cell of Convênio ICMS 166/26 is not read as a row")
    return rows


def main() -> None:
    """Write the tables with --write, or check that they equal the archive."""
    raw = read_archive(SOURCE_ID)
    reading = src.read_source(raw, AS_OF)
    cells = len(src.CEST_CELL_RE.findall(raw))  # every CEST cell of the archive is a row read here
    if cells != sum(1 for r in reading.rows if r.cest):
        sys.exit(f"cest_data: {cells} CEST cells in the archive, rows read do not match")
    check_rows(raw, reading.in_force())
    check_glued(raw)
    coming = read_coming() if AS_OF < COMING_DATE else []
    files = outputs(reading, coming)
    if "--write" in sys.argv:
        for path, text in files.items():
            path.write_bytes(text.encode("utf-8"))
            sys.stdout.write(f"wrote {path.relative_to(ROOT)}\n")
        return
    for path, text in files.items():
        if not path.exists() or path.read_bytes() != text.encode("utf-8"):
            sys.exit(f"cest_data: {path.relative_to(ROOT)} does not equal the archive; run with --write")
    sys.stdout.write("cest_data: the CEST tables equal the archived text\n")


if __name__ == "__main__":
    main()
