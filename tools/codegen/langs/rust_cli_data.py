"""Rust CLI data backend: the bundled data tables and their provenance, for `brasili data`.

Writes packages/rust/cli/src/generated_tables.rs: one DataTable per table of spec/data that a contract reads, named as
the CLI names it (kebab-case), with its sources, data version, licence, notice and rows.

The rows come from the core crate when its static holds every column of the file: rust.py writes that static, and the
core exposes it to the CLI, so the binary carries the table once. A table whose core static drops a column (its
citation columns) gets its own copy of the rows here. The notice of a table is the copy in the core crate
(packages/rust/core/<table>.NOTICE.md), which the CLI reads the way main.rs reads the CBO notice.
"""

import json
import os
from typing import cast

from tools.codegen import model, names
from tools.codegen.model import HEADER, ROOT, Domain

OUT = "packages/rust/cli/src/generated_tables.rs"
CORE = "packages/rust/core"
SPEC_DATA = "spec/data"


def tables(domains: list[Domain]) -> list[tuple[str, Domain, str]]:
    """Return (file stem, domain, key) of every table a contract reads, in name order."""
    found: dict[str, tuple[Domain, str]] = {}
    for d in domains:
        for key, raw in d.contract.get("data", {}).items():
            if "table" in raw:
                found.setdefault(raw["table"].removeprefix("data."), (d, key))
    return [(stem, d, key) for stem, (d, key) in sorted(found.items(), key=lambda kv: names.kebab(kv[0]))]


def core_static(d: Domain, key: str) -> tuple[str, str]:
    """Return the module and the static that rust.py writes for a table in the core crate."""
    ident = f"{names.camel(d.id)}{names.pascal(key)}"
    return f"generated_{names.snake(ident)}", names.upper_snake(ident)


def notice_path(stem: str) -> str | None:
    """Return the path, from the generated file, of the table's notice in the core crate, or None without one."""
    spec = ROOT / SPEC_DATA / f"{stem}.NOTICE.md"
    if not spec.exists():
        return None
    copy = ROOT / CORE / f"{stem}.NOTICE.md"
    if not copy.exists():
        msg = f"{stem}.NOTICE.md is in spec/data, so its copy must sit in {CORE}"
        raise SystemExit(msg)
    return os.path.relpath(copy, (ROOT / OUT).parent).replace(os.sep, "/")


def check_notice(stem: str, raw: dict[str, object], notice: str | None) -> None:
    """Refuse a table whose copyDuty.needs is notice (DEC-203) when it has no notice file."""
    duty = cast("dict[str, str]", raw["copyDuty"])
    if notice is None and duty["needs"] == "notice":
        msg = f"{stem}: its copy duty is a notice, and spec/data/{stem}.NOTICE.md is missing"
        raise SystemExit(msg)


def entry(stem: str, raw: dict[str, object], notice: str | None) -> list[str]:
    """Return one DataTable literal, with the provenance of the file."""
    sources = cast("list[dict[str, str]]", raw["sources"])
    cites = ", ".join(f"({json.dumps(s['id'])}, {json.dumps(s['locator'], ensure_ascii=False)})" for s in sources)
    columns = cast("list[str]", raw["columns"])
    listed = ", ".join(json.dumps(c, ensure_ascii=False) for c in columns)
    return [
        "    DataTable {",
        f"        name: {json.dumps(names.kebab(stem))},",
        f"        data_version: {json.dumps(raw['dataVersion'])},",
        f"        licence: {json.dumps(raw['licence'], ensure_ascii=False)},",
        f"        sources: &[{cites}],",
        f"        notice: {f'Some(include_str!({json.dumps(notice)}))' if notice else 'None'},",
        f"        columns: &[{listed}],",
        f"        rows: {names.snake(stem)}_rows,",
        "    },",
    ]


def core_rows(stem: str, d: Domain, key: str, width: int) -> list[str]:
    """Return the function that reads a table from its core static: one Cell per column."""
    module, static = core_static(d, key)
    # A one-column table is a bare value in the core, not a 1-tuple (rust.py: large_table).
    cells = ["Cell::from(*r)"] if width == 1 else [f"Cell::from(r.{i})" for i in range(width)]
    return [
        "#[rustfmt::skip]",
        f"fn {names.snake(stem)}_rows() -> Vec<Vec<Cell>> {{",
        f"    brasil_interface::{module}::{static}.iter().map(|r| vec![{', '.join(cells)}]).collect()",
        "}",
    ]


def own_rows(stem: str, rows: list[list[object]]) -> list[str]:
    """Return every row of the file, for a table the core does not hold in full, and the function that reads them.

    The rows are the file's own, citation columns included: the model drops those, and this copy needs them.
    """
    if any(not isinstance(v, str) for row in rows for v in row):
        msg = f"{stem}: a table the core does not hold in full must hold text only"
        raise SystemExit(msg)
    static = f"{names.upper_snake(stem)}_ROWS"
    body = [f"    &[{', '.join(json.dumps(v, ensure_ascii=False) for v in row)}]," for row in rows]
    return [
        f"/// The rows of `{stem}` as the file holds them, every column: the core holds only some of them.",
        "#[rustfmt::skip]",
        f"static {static}: &[&[&str]] = &[",
        *body,
        "];",
        "",
        "#[rustfmt::skip]",
        f"fn {names.snake(stem)}_rows() -> Vec<Vec<Cell>> {{",
        f"    {static}.iter().map(|r| r.iter().map(|c| Cell::from(*c)).collect::<Vec<Cell>>()).collect()",
        "}",
    ]


def check_columns(stem: str, raw: dict[str, object]) -> None:
    """Refuse a file whose column names repeat, since a JSON row keys its cells by name."""
    columns = cast("list[str]", raw["columns"])
    if len(set(columns)) != len(columns):
        msg = f"{stem}: column names repeat, so a JSON row cannot key them: {columns}"
        raise SystemExit(msg)


def check_lists(stem: str, table: model.RowTable) -> None:
    """Refuse a list entry that holds `;`: the CSV joins a list cell's entries with `;`."""
    for row in table.rows:
        for value in row:
            if isinstance(value, list) and any(";" in x for x in value):
                msg = f"{stem}: a list entry holds `;`, which the CSV uses to join the entries of a cell: {value}"
                raise SystemExit(msg)


def render(domains: list[Domain]) -> dict[str, str]:
    """Render the table of every bundled data table: its provenance, and its rows from the core or from here."""
    entries: list[str] = []
    fns: list[str] = []
    for stem, d, key in tables(domains):
        raw = json.loads((ROOT / SPEC_DATA / f"{stem}.json").read_text())
        check_columns(stem, raw)
        table = cast("model.RowTable", model.read_table(d.contract.get("data", {})[key]))
        check_lists(stem, table)
        notice = notice_path(stem)
        check_notice(stem, raw, notice)
        entries += entry(stem, raw, notice)
        if len(table.columns) == len(raw["columns"]):
            fns += core_rows(stem, d, key, len(table.columns))
        else:
            fns += own_rows(stem, cast("list[list[object]]", raw["rows"]))
        fns.append("")
    out = [
        f"// {HEADER}",
        "",
        "use crate::data::{Cell, DataTable};",
        "",
        "/// Every bundled data table, in name order, with its provenance and rows (spec/data).",
        "#[rustfmt::skip]",
        "pub static DATA_TABLES: &[DataTable] = &[",
        *entries,
        "];",
        "",
        *fns,
    ]
    return {OUT: "\n".join(out).rstrip("\n") + "\n"}
