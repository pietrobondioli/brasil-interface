"""PHP data tables: the public constants of each data table of a contract, and the literals they hold.

Written to <Domain>Data.php by php.py.
"""

from typing import cast

from tools.codegen import model, names

# Tables the PHP classes read by key: one shared constant per listed column. A repeated key stops the generator.
CODE_KEYED = ("cbo", "cfop", "classTrib", "cid10", "cnae", "nbs", "areaCodes", "municipalities", "ncm", "serviceItem")
KEYED: dict[str, tuple[str, ...]] = {"data.banks": ("ispb", "code"), **{f"data.{t}": ("code",) for t in CODE_KEYED}}


def lit(v: object) -> str:
    """Return the PHP literal of a scalar, or of a list of those (contract data tables)."""
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, str):
        escaped = v.replace("\\", "\\\\").replace("'", "\\'")
        return f"'{escaped}'"
    return "[" + ", ".join(lit(x) for x in cast("list[object]", v)) + "]"


def row_type(table: model.RowTable) -> str:
    """Return the PHP shape of one row, such as `string, string|null`; a cell is null where a row leaves it absent."""
    return ", ".join(
        ("list<string>" if model.is_list_column(table, i) else "string")
        + ("|null" if any(r[i] is None for r in table.rows) else "")
        for i in range(len(table.columns))
    )


def row_table(table: model.KeyTable | model.RowTable) -> model.RowTable:
    """Return a table of rows; a keyed table has no columns to group by."""
    if not isinstance(table, model.RowTable):
        msg = "a grouped table must have rows, not a key map"
        raise SystemExit(msg)
    return table


def text(cell: object) -> str:
    """Return a cell that must hold text; a list or an absent cell cannot be a key or a grouped value."""
    if not isinstance(cell, str):
        msg = f"a key or grouped value must be text, got {cell!r}"
        raise SystemExit(msg)
    return cell


def keyed_lines(name: str, table: model.RowTable, column: str, const: str) -> list[str]:
    """Return one constant of a row table keyed by one of its columns, one row per key."""
    i = table.columns.index(column)
    rows: list[str] = []
    seen: set[str] = set()
    for r in table.rows:
        if r[i] is None:
            continue
        key = text(r[i])
        if key in seen:
            msg = f"{name}: {column} {key!r} repeats; a keyed table holds one row per key"
            raise SystemExit(msg)
        seen.add(key)
        rows.append(f"        {lit(key)} => {lit(r)},")
    doc = f"    /** {table.rule}: keyed by {column}. @var array<array-key, array{{{row_type(table)}}}> */"
    return [doc, f"    public const {const} = [", *rows, "    ];", ""]


def table_lines(name: str, table: model.KeyTable | model.RowTable, keys: tuple[str, ...] = ()) -> list[str]:
    """Return one contract data table as public constants; `keys` are the columns to key rows by."""
    if isinstance(table, model.KeyTable):
        doc = f"    /** {table.rule} */"
        rows = [f"        {lit(k)} => {lit(v)}," for k, v in table.values.items()]
        return [doc, f"    public const {names.upper_snake(name)} = [", *rows, "    ];", ""]
    if keys:
        return [
            line
            for n, column in enumerate(keys)
            for line in keyed_lines(name, table, column, names.upper_snake(name if n == 0 else f"{name}_by_{column}"))
        ]
    doc = f"    /** {table.rule}: {', '.join(table.columns)}. @var list<array{{{row_type(table)}}}> */"
    rows = [f"        {lit(r)}," for r in table.rows]
    return [doc, f"    public const {names.upper_snake(name)} = [", *rows, "    ];", ""]


def group(table: model.RowTable, by: str, value: str) -> dict[str, list[str]]:
    """Return the values of one column under the key of another, in table order."""
    b, v = table.columns.index(by), table.columns.index(value)
    groups: dict[str, list[str]] = {}
    for r in table.rows:
        groups.setdefault(text(r[b]), []).append(text(r[v]))
    return groups


def grouped(d: model.Domain) -> list[tuple[str, dict[str, list[str]]]]:
    """Return the grouped indexes of a domain: each constant's name and its values by key, in table order."""
    if d.id == "areaCode":
        areas = row_table(d.tables["areaCodes"])
        return [("UFS_BY_DDD", group(areas, "ddd", "uf")), ("DDDS_BY_UF", group(areas, "uf", "ddd"))]
    if d.id == "municipality":
        areas = row_table(model.read_table(model.load_contract("areaCode").get("data", {})["areaCodes"]))
        return municipality_groups(row_table(d.tables["municipalities"]), areas)
    return []


def municipality_groups(muni: model.RowTable, areas: model.RowTable) -> list[tuple[str, dict[str, list[str]]]]:
    """Return the codes of each UF and of each DDD. An area code with no municipality row stops the generator."""
    missing = sorted({text(r[0]) for r in areas.rows} - {text(r[0]) for r in muni.rows})
    if missing:
        msg = f"areaCodes names {missing[0]!r}, which municipalities does not have"
        raise SystemExit(msg)
    return [("CODES_BY_UF", group(muni, "uf", "code")), ("CODES_BY_DDD", group(areas, "ddd", "code"))]


def group_lines(name: str, values: dict[str, list[str]]) -> list[str]:
    """Return one grouped index as a constant: each key holds its values as a list."""
    doc = "    /** the values of each key, in table order, grouped from the data tables */"
    rows = [f"        {lit(k)} => {lit(v)}," for k, v in values.items()]
    return [doc, f"    public const {name} = [", *rows, "    ];", ""]
