"""Dart data tables: the const map, or the const list of records, of each data table of a contract.

Written to lib/src/generated/<domain>_data.dart by dart.py. A long text becomes a named const, so every line fits
the page width (_dart_layout.WIDTH).
"""

import textwrap

from tools.codegen import model, names
from tools.codegen.langs._dart_layout import WIDTH, fit, literal


def parts_of(text: str, size: int) -> list[str]:
    """Return a text as Dart literals of at most `size` characters, cut after spaces so the lint keeps a space."""
    parts: list[str] = []
    rest = text
    while len(rest) > size:
        cut = rest.rfind(" ", 0, size) + 1
        if cut == 0:
            msg = f"dart table text has no space to split at: {text!r}"
            raise ValueError(msg)
        parts.append(rest[:cut])
        rest = rest[cut:]
    return [literal(p) for p in [*parts, rest]]


def adjacent(text: str | None, indent: int) -> list[str]:
    """Return a text as Dart lines at `indent`, no comma: adjacent literals when too long, four more each."""
    if text is None or len(literal(text)) + indent + 1 <= WIDTH:
        return [" " * indent + literal(text)]
    parts = parts_of(text, WIDTH - indent - 7)
    return [" " * indent + parts[0], *(" " * (indent + 4) + p for p in parts[1:])]


def long_texts(var: str, table: model.RowTable) -> dict[str, str]:
    """Name each list item too long for its line. Adjacent literals are no list item (lint): the list names a const."""
    long = [x for r in table.rows for c in r if isinstance(c, list) for x in c if len(literal(x)) + 7 > WIDTH]
    return {x: f"_{var}Text{i}" for i, x in enumerate(dict.fromkeys(long), 1)}


def text_decl(name: str, text: str) -> list[str]:
    """Return the top-level const of a long list item: adjacent literals, each line within WIDTH."""
    parts = parts_of(text, WIDTH - 7)
    return [f"const {name} =", *(f"    {p}" for p in parts[:-1]), f"    {parts[-1]};", ""]


def cell_text(cell: str | list[str] | None, names: dict[str, str]) -> str:
    """Return a cell as one Dart literal; a list item too long for its line is written as its const's name."""
    if isinstance(cell, list):
        return "[" + ", ".join(names.get(x, literal(x)) for x in cell) + "]"
    return literal(cell)


def cell_lines(cell: str | list[str] | None, names: dict[str, str]) -> list[str]:
    """Return one cell at the cell indent, no comma. A list too long for a line gets one item per line."""
    if not isinstance(cell, list):
        return adjacent(cell, 4)
    if len(cell_text(cell, names)) + 5 <= WIDTH:
        return ["    " + cell_text(cell, names)]
    return ["    [", *(f"      {names.get(x, literal(x))}," for x in cell), "    ]"]


def row_lines(row: list[str | list[str] | None], names: dict[str, str]) -> list[str]:
    """Return one row of a record table; a row that does not fit a line gets one cell per line."""
    if len(row) == 1:  # a one-column row is a bare value: Dart has no one-field record type
        return [f"  {cell_text(row[0], names)},"]
    flat = fit("  (", [cell_text(c, names) for c in row], "),")
    if all(len(line) <= WIDTH for line in flat):
        return flat
    lines = ["  ("]
    for c in row:
        lines += cell_lines(c, names)
        lines[-1] += ","
    return [*lines, "  ),"]


def table_lines(d: model.Domain, name: str, table: model.KeyTable | model.RowTable) -> list[str]:
    """Return one table: a const map by key, or a const list of Dart records. An absent cell is null."""
    var = names.camel(d.id) + names.pascal(name)
    doc = f"/// {d.id} data `{name}` (rule {table.rule})."
    if isinstance(table, model.KeyTable):
        lists = any(isinstance(v, list) for v in table.values.values())
        head = f"const Map<String, {'List<String>' if lists else 'String'}> {var} = {{"
        rows = [f"  {literal(k)}: {literal(v)}," for k, v in table.values.items()]
        return [doc, head, *rows, "};", ""]
    cells = [
        ("List<String>" if model.is_list_column(table, i) else "String")
        + ("?" if any(r[i] is None for r in table.rows) else "")
        for i in range(len(table.columns))
    ]
    long_names = long_texts(var, table)
    typ = f"List<{cells[0]}>" if len(cells) == 1 else f"List<({', '.join(cells)})>"
    rows = [line for r in table.rows for line in row_lines(r, long_names)]
    head = f"const {typ} {var} = ["
    if len(head) > WIDTH:  # dart format keeps the name on its own line
        head = f"const {typ}\n{var} = ["
    columns = textwrap.wrap(f"/// Columns: {', '.join(table.columns)}.", WIDTH, subsequent_indent="/// ")
    return [
        *(line for text, name in long_names.items() for line in text_decl(name, text)),
        doc,
        *columns,
        *head.split("\n"),
        *rows,
        "];",
        "",
    ]
