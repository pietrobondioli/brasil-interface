"""Build the CEST tables from the archived Convênio ICMS 142/2018, or check that they still match.

Usage: python3 -I spec/tools/cest_data.py [--write | --check]

The archive is spec/evidence/conv-icms-142-2018.html (CONFAZ consolidated text, sha256 in
spec/evidence/index.json). It writes spec/data/cest.json (items in force on AS_OF, rule cest.R5),
spec/data/cest-segments.json (codes of Annex I, rule cest.R6) and spec/data/cest.changes.md
(rows not in force or changed by a note).

A row is in force when the note before it does not mark it as prior text, it is not REVOGADO and
it is not in the superseded colour. Each note is checked against the row it applies to.
"""

from __future__ import annotations

import hashlib
import html
import json
import re
import sys
from dataclasses import dataclass, field
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Final

ROOT: Final = Path(__file__).resolve().parents[2]
HTML_PATH: Final = ROOT / "spec/evidence/conv-icms-142-2018.html"
INDEX: Final = ROOT / "spec/evidence/index.json"
OUT_ITEMS: Final = ROOT / "spec/data/cest.json"
OUT_SEGMENTS: Final = ROOT / "spec/data/cest-segments.json"
OUT_CHANGES: Final = ROOT / "spec/data/cest.changes.md"

AS_OF: Final = date(2026, 12, 22)
SOURCE_ID: Final = "conv-icms-142-2018"
LICENCE: Final = "Ato oficial do CONFAZ (Convênio ICMS 142/2018); sem direito autoral (Lei 9.610/1998, art. 8, IV)."
SUPERSEDED_CLASS: Final = "A9"
SEGMENT_COLUMNS: Final = 3
TWO_DIGIT_YEARS: Final = 100
CENTURY: Final = 2000
TWO_CELLS: Final = 2
CEST_RE: Final = re.compile(r"^\d{2}\.\d{3}\.\d{2}$")
CEST_CELL_RE: Final = re.compile(r"<p[^>]*>\s*\d{2}\.\d{3}\.\d{2}\s*</p>")
ITEM_RE: Final = re.compile(r"^\d+(\.\d+)?$")
TRAILING_DOT_RE: Final = re.compile(r"^\d+(\.\d+)?\.$")
SEGMENT_CODE_RE: Final = re.compile(r"^\d{2}$")
ANNEX_RE: Final = re.compile(r"^ANEXO ([IVXL]+)\b")
NOTE_START_RE: Final = re.compile(r"^(Nova redação|Redação|Revogad|Acrescid)")
NCM_CODE_RE: Final = re.compile(r"^\d{4}(\.\d{2}(\.\d{2})?)?$")
NCM_ENTRY_RE: Final = re.compile(r" (?=\d{3}|Capítulo)")  # an entry starts at 3+ digits or at a chapter
CONVENIO_RE: Final = re.compile(r"Conv(?:ênio|\.)?\s*ICMS\s*(\d+/\d{2})")
DATE_PATTERN: Final = r"(\d{2}\.\d{2}\.\d{2,4})"
SPAN_RE: Final = re.compile(rf"efeitos (?:a partir de |de )?{DATE_PATTERN}\.?\s*a\s*{DATE_PATTERN}")
FROM_RE: Final = re.compile(rf"efeitos (?:a partir de? |a partir )?{DATE_PATTERN}")
UNTIL_RE: Final = re.compile(rf"efeitos at[ée] {DATE_PATTERN}")
ITEM_NUMBER_RE: Final = re.compile(r"(?<![\d.])\d+(?:\.\d+)?(?!\d)")
ITEM_RANGE_RE: Final = re.compile(r"(\d+)(?:\.\d+)? a (\d+)(?:\.\d+)?")


@dataclass(frozen=True)
class Para:
    """A paragraph outside any table."""

    cls: str
    text: str


@dataclass(frozen=True)
class Cell:
    """A table cell: its text and the joined classes of its paragraphs."""

    text: str
    cls: str


@dataclass(frozen=True)
class Note:
    """A note row. kind: new, added, revoked, old (prior text) or never (sem efeitos)."""

    text: str
    kind: str
    convenio: str | None
    start: date | None
    end: date | None
    items: frozenset[str]


@dataclass(frozen=True)
class Row:
    """An item row of an annex, with its status on AS_OF."""

    annex: str
    item: str
    cest: str
    ncm: list[str]
    description: str
    status: str
    note: Note | None


@dataclass
class Reading:
    """Everything read from the archive."""

    rows: list[Row] = field(default_factory=list[Row])
    segments: list[tuple[str, str]] = field(default_factory=list[tuple[str, str]])
    typos: list[str] = field(default_factory=list[str])
    problems: list[str] = field(default_factory=list[str])

    def in_force(self) -> list[Row]:
        """Return the rows in force on AS_OF."""
        return [r for r in self.rows if r.status == "vigente"]


@dataclass
class State:
    """Where the reader is in the document."""

    annex: str = ""
    erratum: str = ""
    pending: list[Note] = field(default_factory=list[Note])
    note_after_row: bool = False
    last_item: str = ""


class _Parser(HTMLParser):
    """Collects paragraphs outside tables, and the cells of each table row, in document order."""

    def __init__(self) -> None:
        """Start with no table open."""
        super().__init__(convert_charrefs=True)
        self.events: list[Para | list[Cell]] = []
        self._tables = 0
        self._row: list[Cell] | None = None
        self._cell: list[tuple[str, str]] | None = None
        self._para: list[str] | None = None
        self._para_cls = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Open a table, row, cell or paragraph."""
        if tag == "table":
            self._tables += 1
        elif tag == "tr" and self._tables:
            self._row = []
        elif tag == "td" and self._row is not None:
            self._cell = []
        elif tag == "p":
            self._para = []
            self._para_cls = dict(attrs).get("class") or ""

    def handle_endtag(self, tag: str) -> None:
        """Close what was opened."""
        if tag == "p" and self._para is not None:
            text = norm("".join(self._para))
            if self._cell is not None:
                self._cell.append((text, self._para_cls))
            elif self._tables == 0:
                self.events.append(Para(self._para_cls, text))
            self._para = None
        elif tag == "td" and self._cell is not None and self._row is not None:
            text = norm(" ".join(t for t, _ in self._cell))
            self._row.append(Cell(text, "".join(c for _, c in self._cell)))
            self._cell = None
        elif tag == "tr" and self._row is not None:
            self.events.append(self._row)
            self._row = None
        elif tag == "table":
            self._tables -= 1

    def handle_data(self, data: str) -> None:
        """Keep text inside a paragraph."""
        if self._para is not None:
            self._para.append(data)


def norm(text: str) -> str:
    """Collapse white space and trim."""
    return re.sub(r"\s+", " ", text).strip()


def parse_date(text: str) -> date:
    """Read dd.mm.yy or dd.mm.yyyy."""
    day, month, year = text.split(".")
    return date(int(year) + (CENTURY if int(year) < TWO_DIGIT_YEARS else 0), int(month), int(day))


def canon_item(item: str) -> str:
    """Return '15.0' for '15' and '15.0', and keep '1.1' as it is."""
    whole, _, tenth = item.partition(".")
    return f"{whole}.{tenth or '0'}"


def split_ncm(cell: str) -> list[str]:
    """Split an NCM cell into its texts as printed. Joining them with a space gives the cell back."""
    return NCM_ENTRY_RE.split(cell) if cell else []


def note_items(text: str) -> frozenset[str]:
    """Return the items a note names: 'itens 16.1 e 16.2' gives both, 'itens 16 a 27' gives 16.0 to 27.0."""
    head = re.split(r", efeitos| efeitos| do Anexo | ao Anexo | em [“\"]| pelo Conv", text)[0]
    items = {canon_item(n) for n in ITEM_NUMBER_RE.findall(head)}
    for first, last in ITEM_RANGE_RE.findall(head):
        items |= {f"{n}.0" for n in range(int(first), int(last) + 1)}
    return frozenset(items)


def classify_note(text: str) -> Note:
    """Describe a note row by its wording, not its colour class: the source is inconsistent there."""
    convenio = CONVENIO_RE.search(text)
    start: date | None = None
    end: date | None = None
    if span := SPAN_RE.search(text):
        start, end = parse_date(span.group(1)), parse_date(span.group(2))
    elif from_match := FROM_RE.search(text):
        start = parse_date(from_match.group(1))
    elif until_match := UNTIL_RE.search(text):
        end = parse_date(until_match.group(1))
    if "sem efeitos" in text:
        kind = "never"
    elif end or text.startswith(("Redação original", "Redação anterior")):
        kind = "old"
    elif text.startswith("Revogad"):
        kind = "revoked"
    elif text.startswith(("Acrescid", "Redação acrescida")):
        kind = "added"
    else:
        kind = "new"
    return Note(text, kind, convenio.group(1) if convenio else None, start, end, note_items(text))


def read_source() -> Reading:
    """Read the archive into rows, segments, typos and problems."""
    parser = _Parser()
    parser.feed(HTML_PATH.read_text(encoding="utf-8", errors="replace"))
    reading = Reading()
    state = State()
    for event in parser.events:
        if isinstance(event, Para):
            if heading := ANNEX_RE.match(event.text):
                state.annex, state.erratum, state.pending = heading.group(1), "", []
            elif event.text in ("onde se lê:", "leia-se:"):
                state.erratum = event.text[:-1]
        else:
            _table_row(event, state, reading)
    _check(reading)
    return reading


def _table_row(cells: list[Cell], state: State, reading: Reading) -> None:
    """Route a table row to the segment, note or item reader."""
    texts = [c.text for c in cells]
    if not any(texts):
        return
    if state.annex == "I":
        if len(texts) == SEGMENT_COLUMNS and SEGMENT_CODE_RE.match(texts[2]) and texts[1]:
            reading.segments.append((texts[2], texts[1]))  # column 1 is a row counter
        return
    if len(texts) <= TWO_CELLS and not ITEM_RE.match(texts[0]) and not CEST_RE.match(texts[0]):
        if NOTE_START_RE.match(texts[0]):
            state.pending = [classify_note(texts[0])]  # a note starts a new block
            state.note_after_row = True
        return
    item = texts[0]
    if TRAILING_DOT_RE.match(item):
        reading.typos.append(f"Anexo {state.annex}: item {item} printed with a trailing dot; read as {item[:-1]}")
        item = item[:-1]
    if ITEM_RE.match(item):  # other rows are header rows, titles and forms
        _item_row(item, cells, state, reading)


def _item_row(item: str, cells: list[Cell], state: State, reading: Reading) -> None:
    """Read one item row: its CEST, status, NCM and description."""
    texts = [c.text for c in cells]
    cest = texts[1] if len(texts) > 1 and CEST_RE.match(texts[1]) else ""
    revoked = "REVOGADO" in texts
    if not cest and not revoked:
        reading.problems.append(f"Anexo {state.annex}: item {item} has no CEST and is not REVOGADO")
        return
    superseded = cells[0].cls.startswith(SUPERSEDED_CLASS) or (
        len(cells) > 1 and cells[1].cls.startswith(SUPERSEDED_CLASS)
    )
    note = _pick_note(item, superseded=superseded, state=state, reading=reading)
    status = _status(revoked=revoked, note=note, superseded=superseded, erratum=state.erratum)
    fields = [t for t in texts[2:] if t and t != "REVOGADO"]
    printed = " ".join(fields[:-1])
    ncm, description = split_ncm(printed), (fields[-1] if fields else "")
    where = f"{cest or 'item ' + item} in Anexo {state.annex}"
    if " ".join(ncm) != printed:
        reading.problems.append(f"{where}: the NCM split does not give the printed cell")
    _check_row(status=status, note=note, where=where, erratum=state.erratum, reading=reading)
    if not revoked and not description:
        reading.problems.append(f"{where}: no description in {texts}")
    if state.erratum:
        text = f'Retificação do Anexo XXVII (DOU 31.12.18), trecho "{state.erratum}"'
        note = Note(text, "old", None, None, None, frozenset())
    reading.rows.append(Row(state.annex, item, cest, ncm, description, status, note))
    state.note_after_row = False
    state.last_item = canon_item(item)


def _pick_note(item: str, *, superseded: bool, state: State, reading: Reading) -> Note | None:
    """Choose the note for a row and drop the notes that are used up."""
    key = canon_item(item)
    matched = [n for n in state.pending if key in n.items]
    named_before = bool(state.pending) and bool(state.pending[-1].items)
    if not matched and state.note_after_row and named_before and key == state.last_item:
        # The note names another item but sits between two rows of this one: it is theirs.
        matched = state.pending[-1:]
        named = ", ".join(sorted(state.pending[-1].items))
        reading.typos.append(
            f"Anexo {state.annex}: nota cita o item {named}, mas fica entre duas linhas do item {item}; "
            "aplicada a esta linha"
        )
    loose = [n for n in state.pending if not n.items]
    note = (matched or loose or [None])[-1]
    if note is not None and not note.items and not superseded:
        state.pending = [n for n in state.pending if n is not note]  # a note with no item covers one row
    if not matched and not (loose and superseded):
        state.pending = [n for n in state.pending if not n.items]
    return note


def _status(*, revoked: bool, note: Note | None, superseded: bool, erratum: str) -> str:
    """Return the status of a row: revogado, fora de vigor or vigente."""
    kind = note.kind if note else None
    if revoked:
        return "revogado"
    if erratum or kind in ("old", "never") or (kind is None and superseded):
        return "fora de vigor"
    return "vigente"


def _check_row(*, status: str, note: Note | None, where: str, erratum: str, reading: Reading) -> None:
    """Record a row whose note and status disagree, or whose note is outside AS_OF."""
    kind = note.kind if note else None
    if status == "revogado" and kind != "revoked":
        reading.problems.append(f"{where}: REVOGADO without a revoke note")
    if status == "fora de vigor" and kind is None and not erratum:
        reading.problems.append(f"{where}: superseded row without a note")
    if status == "vigente" and kind == "revoked":
        reading.problems.append(f"{where}: revoke note but the row is not REVOGADO")
    if note and note.start and note.start > AS_OF:
        reading.problems.append(f"{where}: text starts after {AS_OF}")
    if note and note.end and note.end >= AS_OF:
        reading.problems.append(f"{where}: superseded text still in force on {AS_OF}")


def _check(reading: Reading) -> None:
    """Check the rows in force: codes of Annex I, and one row per annex, item and CEST."""
    segment_codes = {code for code, _ in reading.segments}
    in_force = reading.in_force()
    for row in in_force:
        if row.cest[:2] not in segment_codes:
            reading.problems.append(f"{row.cest} in Anexo {row.annex}: segment not in Annex I")
    seen = [(r.annex, canon_item(r.item), r.cest) for r in in_force]
    for key in sorted({k for k in seen if seen.count(k) > 1}):
        reading.problems.append(f"two rows in force for the same annex, item and CEST: {key}")


def head(data_id: str, rule: str, columns: list[str], locator: str) -> dict[str, object]:
    """Return the head of a data table."""
    return {
        "id": data_id,
        "dataVersion": AS_OF.isoformat(),
        "sources": [{"id": SOURCE_ID, "locator": locator}],
        "licence": LICENCE,
        "rule": rule,
        "columns": columns,
    }


def render(table_head: dict[str, object], body: list[list[object]]) -> str:
    """Return JSON in the house layout: the head on its own lines, one array per row."""
    lines = [json.dumps(r, ensure_ascii=False) for r in body]
    text = json.dumps(table_head, ensure_ascii=False, indent=2)[:-2]  # drop the closing brace
    return text + ',\n  "rows": [\n    ' + ",\n    ".join(lines) + "\n  ]\n}\n"


def changes_md(reading: Reading) -> str:
    """Return the changes list: summary, typos, NCM values that are not codes, and every changed row."""
    rows = reading.rows
    in_force = reading.in_force()
    listed = [r for r in rows if r.status != "vigente" or (r.note and r.note.kind in ("new", "added"))]
    odd_ncm = [r for r in in_force if not r.ncm or not all(NCM_CODE_RE.match(t.rstrip(",")) for t in r.ncm)]
    revoked = [r for r in rows if r.status == "revogado"]

    lines = [
        "# CEST: itens fora de vigor, revogados e alterados",
        "",
        f"Fonte: `{SOURCE_ID}` (texto consolidado do CONFAZ, `spec/evidence/conv-icms-142-2018.html`).",
        f"Situação em {AS_OF.strftime('%d/%m/%Y')}, gerada por `spec/tools/cest_data.py`. Não editar à mão.",
        "",
        f"- Itens vigentes (em `spec/data/cest.json`): {len(in_force)}.",
        f"- Linhas fora de vigor: {sum(r.status == 'fora de vigor' for r in rows)}.",
        f"- Linhas revogadas: {len(revoked)}, das quais {sum(1 for r in revoked if not r.cest)} sem CEST na fonte.",
        f"- Vigentes alterados por nota (Nova redação): {sum(r.note.kind == 'new' for r in in_force if r.note)}.",
        f"- Vigentes incluídos por nota (Acrescido): {sum(r.note.kind == 'added' for r in in_force if r.note)}.",
        "- Retificação do Anexo XXVII (Anexo XXIX, DOU de 31.12.18): as duas linhas (itens 6 e 7) repetem o texto",
        "  original de 2018, substituído pelas notas do Anexo XXVII (Conv. ICMS 150/20). Ficam fora de vigor.",
        "",
        "## Ajustes de digitação na fonte",
        "",
        *[f"- {t}" for t in reading.typos],
        "",
        "## NCM fora do formato de código, na fonte (texto como está, vigentes)",
        "",
        "A fonte tem NCM truncados (por exemplo `4010.3`), capítulos (`Capítulo 33`) e vazios.",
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


def outputs(reading: Reading) -> dict[Path, str]:
    """Return the text of every generated file, keyed by path."""
    if reading.problems:
        sys.exit("cest_data: the source does not read cleanly:\n  " + "\n  ".join(reading.problems))
    items: list[list[object]] = [[r.cest, r.annex, r.item, r.ncm, r.description] for r in reading.in_force()]
    segments: list[list[object]] = [list(s) for s in reading.segments]
    items_head = head(
        "data.cest",
        "cest.R5",
        ["CEST", "ANEXO", "ITEM", "NCM", "DESCRICAO"],
        "Anexos II a XXIX, linhas com CEST vigentes em 2026-12-22; ANEXO é o anexo em que a linha está",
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
        OUT_CHANGES: changes_md(reading),
    }


def check_archive() -> None:
    """Fail if the archived HTML does not match its sha256 in evidence/index.json."""
    entries = json.loads(INDEX.read_text(encoding="utf-8"))["sources"]
    entry = next(e for e in entries if e["id"] == SOURCE_ID)
    if hashlib.sha256(HTML_PATH.read_bytes()).hexdigest() != entry["parts"][0]["sha256"]:
        sys.exit("cest_data: archived HTML does not match its sha256 in evidence/index.json")


def check_rows(raw: str, in_force: list[Row]) -> None:
    """Fail unless each row in force is a table row of the archive. Spaces and markup are ignored."""
    trs = [
        re.sub(r"\s+", "", html.unescape(re.sub(r"<[^>]+>", " ", tr)))
        for tr in re.findall(r"<tr[^>]*>.*?</tr>", raw, flags=re.DOTALL)
    ]
    for row in in_force:
        needle = [re.sub(r"\s+", "", k) for k in (row.cest, row.item, row.description)]
        if not any(all(n in tr for n in needle) for tr in trs):
            sys.exit(f"cest_data: no row of the archive matches {row.annex} {row.item} {row.cest}")


def main() -> None:
    """Write the tables with --write, or check that they equal the archive."""
    check_archive()
    raw = HTML_PATH.read_text(encoding="utf-8", errors="replace")
    reading = read_source()
    cells = len(CEST_CELL_RE.findall(raw))  # every CEST cell of the archive is a row read here
    if cells != sum(1 for r in reading.rows if r.cest):
        sys.exit(f"cest_data: {cells} CEST cells in the archive, rows read do not match")
    check_rows(raw, reading.in_force())
    files = outputs(reading)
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
