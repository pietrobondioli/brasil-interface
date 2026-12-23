"""Read the archived CONFAZ text of Convênio ICMS 142/2018 into item rows, each with its status on a date.

Used by spec/tools/cest_data.py. The status rule is R5 in spec/domains/cest/rules.pt-br.md.
A row is in force when its note (if any) is in force on the date, it is not REVOGADO, and it is not
prior text. Each note is checked against the row it applies to.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import date
from html.parser import HTMLParser
from typing import Final

SUPERSEDED_CLASS: Final = "A9"
SEGMENT_COLUMNS: Final = 3
TWO_CELLS: Final = 2
COMING_COLUMNS: Final = 4
TWO_DIGIT_YEARS: Final = 100
CENTURY: Final = 2000
CEST_RE: Final = re.compile(r"^\d{2}\.\d{3}\.\d{2}$")
CEST_CELL_RE: Final = re.compile(r"<p[^>]*>\s*\d{2}\.\d{3}\.\d{2}\s*</p>")
ITEM_RE: Final = re.compile(r"^\d+(\.\d+)?$")
TRAILING_DOT_RE: Final = re.compile(r"^\d+(\.\d+)?\.$")
SEGMENT_CODE_RE: Final = re.compile(r"^\d{2}$")
ANNEX_RE: Final = re.compile(r"^ANEXO ([IVXL]+)\b")
NOTE_START_RE: Final = re.compile(r"^(Nova redação|Redação|Revogad|Acrescid)")
NCM_ENTRY_RE: Final = re.compile(r" (?=\d{3}|Capítulo)")  # an NCM entry starts at 3+ digits or at a chapter
CONVENIO_RE: Final = re.compile(r"Conv(?:ênio|\.)?\s*ICMS\s*(\d+/\d{2})")
DATE_PATTERN: Final = r"(\d{2}\.\d{2}\.\d{2,4})"
SPAN_RE: Final = re.compile(rf"efeitos (?:a partir de |de )?{DATE_PATTERN}\.?\s*a\s*{DATE_PATTERN}")
FROM_RE: Final = re.compile(rf"efeitos (?:a partir de? |a partir )?{DATE_PATTERN}")
UNTIL_RE: Final = re.compile(rf"efeitos at[ée] {DATE_PATTERN}")
ITEM_NUMBER_RE: Final = re.compile(r"(?<![\d.])\d+(?:\.\d+)?(?!\d)")
ITEM_RANGE_RE: Final = re.compile(r"(\d+)(?:\.\d+)? a (\d+)(?:\.\d+)?")
TYPO_RE: Final = re.compile(r"[a-zà-ú][Rr]edação|\d+\.\d+do\b|sem feitos|, ,")  # typos in the source text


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
    """An item row of an annex, with its status on the table's date."""

    annex: str
    item: str
    cest: str
    ncm: list[str]
    description: str
    status: str
    note: Note | None


@dataclass
class Reading:
    """Everything read from the archive. item_rows counts every row that has an item number."""

    rows: list[Row] = field(default_factory=list[Row])
    segments: list[tuple[str, str]] = field(default_factory=list[tuple[str, str]])
    typos: list[str] = field(default_factory=list[str])
    problems: list[str] = field(default_factory=list[str])
    item_rows: int = 0

    def in_force(self) -> list[Row]:
        """Return the rows in force on the table's date."""
        return [r for r in self.rows if r.status == "vigente"]


@dataclass
class State:
    """Where the reader is in the document."""

    annex: str = ""
    erratum: str = ""
    pending: list[Note] = field(default_factory=list[Note])
    note_after_row: bool = False
    last_item: str = ""
    block: Note | None = None  # the note of the superseded rows being read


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
    elif text.startswith(("Redação original", "Redação anterior")) or (end and not start):
        kind = "old"  # prior text; a "Nova redação" with an end date is new text whose date decides (R5)
    elif text.startswith("Revogad"):
        kind = "revoked"
    elif text.startswith(("Acrescid", "Redação acrescida")):
        kind = "added"
    else:
        kind = "new"
    return Note(text, kind, convenio.group(1) if convenio else None, start, end, note_items(text))


def in_force_on(note: Note, as_of: date) -> bool:
    """Return whether the note's period includes as_of. An open start or end does not limit it."""
    return (note.start is None or note.start <= as_of) and (note.end is None or as_of <= note.end)


def read_source(raw: str, as_of: date) -> Reading:
    """Read the archive into rows, segments, typos and problems, with each row's status on as_of."""
    parser = _Parser()
    parser.feed(raw)
    reading = Reading()
    state = State()
    for event in parser.events:
        if isinstance(event, Para):
            _scan(event.text, state.annex, reading)
            if heading := ANNEX_RE.match(event.text):
                state.annex, state.erratum, state.pending, state.block = heading.group(1), "", [], None
            elif event.text in ("onde se lê:", "leia-se:"):
                state.erratum = event.text[:-1]
        else:
            for cell in event:
                _scan(cell.text, state.annex, reading)
            _table_row(event, state, reading, as_of)
    _check(reading)
    return reading


def read_coming(raw: str) -> list[Row]:
    """Read the rows of Anexo XIV in Convênio ICMS 166/26, which replaces the whole annex."""
    parser = _Parser()
    parser.feed(raw)
    return [
        Row("XIV", cells[0].text, cells[1].text, split_ncm(cells[2].text), cells[3].text, "entra", None)
        for cells in (e for e in parser.events if isinstance(e, list))
        if len(cells) == COMING_COLUMNS and ITEM_RE.match(cells[0].text) and CEST_RE.match(cells[1].text)
    ]


def _scan(text: str, annex: str, reading: Reading) -> None:
    """Log every typo of the source that TYPO_RE finds in this text."""
    for found in TYPO_RE.finditer(text):
        reading.typos.append(f'Anexo {annex or "(início)"}: "{found.group(0)}" em "{text[:90]}"')


def _table_row(cells: list[Cell], state: State, reading: Reading, as_of: date) -> None:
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
        reading.item_rows += 1
        _item_row(item, cells, state, reading, as_of)


def _item_row(item: str, cells: list[Cell], state: State, reading: Reading, as_of: date) -> None:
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
    if state.erratum:  # the 2018 errata of Annex XXVII, replaced by the notes of 150/20
        text = f'Retificação do Anexo XXVII (DOU 31.12.18), trecho "{state.erratum}"'
        note = Note(text, "old", None, None, None, frozenset())
    status = _status(revoked=revoked, note=note, superseded=superseded, as_of=as_of)
    fields = [t for t in texts[2:] if t and t != "REVOGADO"]
    printed = " ".join(fields[:-1])
    ncm, description = split_ncm(printed), (fields[-1] if fields else "")
    where = f"{cest or 'item ' + item} in Anexo {state.annex}"
    if " ".join(ncm) != printed:
        reading.problems.append(f"{where}: the NCM split does not give the printed cell")
    _check_row(status=status, note=note, where=where, as_of=as_of, reading=reading)
    if not revoked and not description:
        reading.problems.append(f"{where}: no description in {texts}")
    reading.rows.append(Row(state.annex, item, cest, ncm, description, status, note))
    state.note_after_row = False
    state.last_item = canon_item(item)


def _pick_note(item: str, *, superseded: bool, state: State, reading: Reading) -> Note | None:
    """Choose the note for a row and drop the notes that are used up.

    A note that names items applies to those rows. A note with no item (for example "Redação original,
    efeitos até ...") covers the next row, whatever its colour, because the colour is not reliable. The
    superseded rows that follow it in a block share its note.
    """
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
    if matched:
        note: Note | None = matched[-1]
    elif loose:  # a note with no item covers the next row
        note = loose[-1]
        state.pending = [n for n in state.pending if n is not note]
    else:  # a superseded row after a superseded row is part of the same block of prior text
        note = state.block if superseded else None
    if not matched:  # an item note is spent at the first row it does not name
        state.pending = [n for n in state.pending if not n.items]
    state.block = note if superseded else None
    return note


def _status(*, revoked: bool, note: Note | None, superseded: bool, as_of: date) -> str:
    """Return the status of a row on as_of: revogado, fora de vigor or vigente (R5)."""
    kind = note.kind if note else None
    if revoked:
        return "revogado"
    if kind in ("old", "never") or (kind is None and superseded):
        return "fora de vigor"
    if note is not None and not in_force_on(note, as_of):
        return "fora de vigor"
    return "vigente"


def _check_row(*, status: str, note: Note | None, where: str, as_of: date, reading: Reading) -> None:
    """Record a row whose status and note disagree, or whose note dates do not fit as_of."""
    kind = note.kind if note else None
    if status == "revogado" and kind != "revoked":
        reading.problems.append(f"{where}: REVOGADO without a revoke note")
    if status == "fora de vigor" and kind is None:
        reading.problems.append(f"{where}: out of force without a note")
    if status == "vigente" and kind == "revoked":
        reading.problems.append(f"{where}: revoke note but the row is not REVOGADO")
    if note and note.start and note.start > as_of:
        reading.problems.append(f"{where}: text starts after {as_of}")
    if note and kind == "old" and note.end and note.end >= as_of:
        reading.problems.append(f"{where}: prior text still in force on {as_of}")


def _check(reading: Reading) -> None:
    """Check the totals, the reason of each row out of force, segments, and one row per annex, item and CEST."""
    counts = Counter(r.status for r in reading.rows)
    if sum(counts.values()) != reading.item_rows or set(counts) - {"vigente", "fora de vigor", "revogado"}:
        reading.problems.append("rows read do not add up to the item rows counted")
    for row in reading.rows:
        if row.status != "vigente" and row.note is None and row.status != "revogado":
            reading.problems.append(f"{row.cest or row.item} in Anexo {row.annex}: out of force with no reason")
    segment_codes = {code for code, _ in reading.segments}
    in_force = reading.in_force()
    for row in in_force:
        if row.cest[:2] not in segment_codes:
            reading.problems.append(f"{row.cest} in Anexo {row.annex}: segment not in Annex I")
    seen = [(r.annex, canon_item(r.item), r.cest) for r in in_force]
    for key in sorted({k for k in seen if seen.count(k) > 1}):
        reading.problems.append(f"two rows in force for the same annex, item and CEST: {key}")
