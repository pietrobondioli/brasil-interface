"""Java data tables: the Map field, or the text rows, of each data table of a contract.

Written to Data.java and to one class per large table by java.py, in google-java-format's layout.
"""

import json

from tools.codegen import model

WIDTH = 100
IND = "  "
# One constant holds at most 65,535 bytes of UTF-8 (JVMS 4.4.7).
CHUNK = 60_000


def java_value(v: str | list[str]) -> str:
    """Return a data table value as a Java literal: a string, or a List.of of strings."""
    if isinstance(v, list):
        return f"List.of({', '.join(json.dumps(x, ensure_ascii=False) for x in v)})"
    return json.dumps(v, ensure_ascii=False)  # the text is UTF-8 in the source, as the text blocks are


def key_table(name: str, table: model.KeyTable) -> list[str]:
    """Return a table read by key as a Map field."""
    typ = "List<String>" if any(isinstance(v, list) for v in table.values.values()) else "String"
    entries = [f"{IND * 5}Map.entry({json.dumps(k)}, {java_value(v)})," for k, v in table.values.items()]
    entries[-1] = entries[-1][:-1] + ");"
    return [
        f"{IND}// {table.rule}",
        f"{IND}static final Map<String, {typ}> {name} =",
        f"{IND * 3}Map.ofEntries(",
        *entries,
        "",
    ]


def chunks(rows: list[str]) -> list[list[str]]:
    """Return the rows in groups that each fit in one string constant."""
    out: list[list[str]] = [[]]
    size = 0
    for row in rows:
        length = len(row.encode()) + 1
        if size + length > CHUNK:
            out.append([])
            size = 0
        out[-1].append(row)
        size += length
    return out


def wrap(row: str) -> list[str]:
    """Return the lines of one row, each within WIDTH. A broken line ends in a text block backslash."""
    room = WIDTH - len(IND * 5) - 1
    out: list[str] = []
    while len(row) > room:
        cut = row.rfind(" ", 1, room + 1)
        cut = cut if cut > 0 else room
        out.append(row[:cut] + "\\")
        row = row[cut:]
    # A text block drops the spaces at the end of a line, so the last one is written as \s (DEC-213).
    return [*out, (row[:-1] + "\\s") if row.endswith(" ") else row]


def row_table(name: str, table: model.RowTable) -> list[str]:
    """Return a table of rows as text: one row per line, `|` between cells, nothing for an absent cell."""
    lines = [
        f"{IND}// {table.rule}: {', '.join(table.columns)}",
        f"{IND}static final List<String> {name} =",
        f"{IND * 3}List.of(",
    ]
    for chunk in chunks(["|".join(model.cell_text(c) for c in r) for r in table.rows]):
        lines += [
            f'{IND * 5}"""',
            *(f"{IND * 5}{line}" for row in chunk for line in wrap(row)),
            f'{IND * 5}""",',
        ]
    lines[-1] = lines[-1][:-1] + ");"
    return [*lines, ""]
