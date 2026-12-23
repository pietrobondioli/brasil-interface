"""Rust backend: signature pins, and the contract data tables of the core crate.

Writes packages/rust/conformance/src/generated.rs (the index: one `mod` line per area), one pins file per area
in packages/rust/conformance/src/generated/<area>.rs, packages/rust/core/src/generated_data.rs and one
generated_<table>.rs per large table. The dispatch is in rust_cli.py: the eval program, the CLI and the MCP
server call the library through the same one. The rest of packages/rust is hand-written. The output must
already be rustfmt-clean, because `make fmt` checks it and nothing reformats it here.
"""

import json

from tools.codegen import names
from tools.codegen.model import HEADER, Domain, Function, KeyTable, RowTable, inner, is_list_column, record_name

OUT = "packages/rust/conformance/src/generated.rs"
AREAS = "packages/rust/conformance/src/generated"
CORE = "packages/rust/core/src"
WIDTH = 100
# rustfmt lays out the values of a tuple on one line up to 60 columns (fn_call_width), measured with rustfmt 1.9.
FN_CALL_WIDTH = 60
# rustfmt keeps a use list on one line up to 98 columns, and an item line of a wrapped list up to 99 (its
# trailing comma counts against the 100 limit). Measured with rustfmt 1.9, not from its docs.
USE_ONE_LINE = 98
USE_ITEM_LINE = 99
SCALARS = {"string": "String", "decimal": "String", "date": "String", "uf": "String", "bool": "bool", "int": "i64"}
CRATES = {"core": "brasil_interface", "apis": "brasil_interface_apis"}


def module_of(d: Domain) -> str:
    """Return the Rust module name of a domain."""
    return names.snake(d.id)


def area_of(d: Domain) -> str:
    """Return the file and module name of a domain's pins: the apis half of a split domain (DEC-3) gets `_apis`."""
    return f"{module_of(d)}_apis" if d.split == "apis" else module_of(d)


def path_of(d: Domain) -> str:
    """Return a domain's module path where both crates are in view.

    The apis half of a split domain (DEC-3) is written in full, because its module has the core half's name.
    """
    return f"brasil_interface_apis::{module_of(d)}" if d.split == "apis" else module_of(d)


def owned_type(t: str, m: str) -> str:
    """Return the Rust type of a returned contract type, in the domain's module."""
    if (item := inner(t, "list")) is not None:
        return f"Vec<{owned_type(item, m)}>"
    if (item := inner(t, "optional")) is not None:
        return f"Option<{owned_type(item, m)}>"
    return SCALARS.get(t) or f"{m}::{record_name(t)}"


def param_type(t: str, m: str) -> str:
    """Return the Rust type of a parameter: text and records are borrowed."""
    owned = owned_type(t, m)
    return {"String": "&str", "i64": "i64"}.get(owned) or f"&{owned}"


def ret_type(f: Function, d: Domain) -> str:
    """Return the Rust return type of a function's public signature."""
    plain = owned_type(f.returns, path_of(d))
    if not f.can_fail:
        return plain
    return f"Called<{plain}>" if d.package == "apis" else f"Result<{plain}, Error>"


def pin(params: list[str], returns: str, target: str) -> list[str]:
    """Return one pin, broken the way rustfmt breaks it when it is wider than WIDTH."""
    head = f"const _: fn({', '.join(params)}) -> {returns} ="
    one = f"{head} {target};"
    if len(one) <= WIDTH:
        return [one]
    if len(head) <= WIDTH:
        return [head, f"    {target};"]
    last = f") -> {returns} = {target};"
    if len(last) <= WIDTH:
        return ["const _: fn(", *(f"    {p}," for p in params), last]
    return ["const _: fn(", *(f"    {p}," for p in params), f") -> {returns} =", f"    {target};"]


CLIENT_KEYS = {"baseUrl", "timeout", "userAgent"}


def options_type(d: Domain, f: Function, module: str | None = None) -> str:
    """Return the options type of a function.

    The clients share ClientOptions. A call with an option of its own has its own type, which holds the client options
    too (C-NET-5).
    """
    own = {o.name for o in f.options} - CLIENT_KEYS
    if d.package == "apis" and not own:
        return "ClientOptions"
    return f"{module or path_of(d)}::{names.pascal(f.op)}Options"


def pins(d: Domain) -> list[str]:
    """Return the signature pins of a domain: one per function, and one per options form."""
    m = path_of(d)
    out: list[str] = []
    for f in d.functions:
        params = [param_type(p["type"], m) for p in f.params]
        base = names.snake(f.op)
        out += pin(params, ret_type(f, d), f"{m}::{base}")
        if f.options:
            out += pin([*params, options_type(d, f)], ret_type(f, d), f"{m}::{base}_with")
    return out


def field(name: str) -> str:
    """Return a record field's Rust name: a keyword becomes a raw identifier (C-NAME-5)."""
    return f"r#{name}" if name == "type" else names.snake(name)


def fit(head: str, items: list[str], tail: str, width: int, pad: str = "") -> list[str]:
    """Return `head items tail` on one line, or one item per line when the items are wider than `width`."""
    one = ", ".join(items)
    return [f"{head}{pad}{one}{pad}{tail}"] if len(one) <= width else [head, *(f"    {x}," for x in items), tail]


def use(crate: str, items: list[str]) -> list[str]:
    """Return a use line, its items filled into lines when they do not fit on one (rustfmt style)."""
    one = f"use {crate}::{{{', '.join(items)}}};"
    if len(one) <= USE_ONE_LINE:
        return [one]
    lines = ["   "]
    for item in items:
        if len(lines[-1]) + len(item) + 2 > USE_ITEM_LINE:
            lines.append("   ")
        lines[-1] += f" {item},"
    return [f"use {crate}::{{", *lines, "};"]


def key_table(name: str, table: KeyTable) -> list[str]:
    """Return a table read by key, as a slice of pairs."""
    is_list = any(isinstance(v, list) for v in table.values.values())
    ty = "&[(&str, &[&str])]" if is_list else "&[(&str, &str)]"
    pairs = [[json.dumps(k), rs_value(v)] for k, v in table.values.items()]
    entries = [line for cells in pairs for line in tuple_lines(cells, "    ", ",")]
    return [
        f"/// {table.rule}.",
        f"pub const {name}: {ty} = &[",
        *entries,
        "];",
        "",
    ]


def row_table(name: str, stem: str, table: RowTable) -> list[str]:
    """Return a table of rows: a struct with one field per column, and a slice of them."""
    nullable = [any(row[i] is None for row in table.rows) for i in range(len(table.columns))]
    fields = [names.snake(c) for c in table.columns]
    out = [f"/// One row of [`{name}`] ({table.rule}).", f"pub struct {stem}Row {{"]
    for i, (field, none) in enumerate(zip(fields, nullable, strict=True)):
        out.append(f"    pub {field}: {rust_type(table, i, none=none)},")
    out += ["}", "", f"/// {table.rule}.", f"pub const {name}: &[{stem}Row] = &["]
    for row in table.rows:
        out.append(f"    {stem}Row {{")
        for field, none, value in zip(fields, nullable, row, strict=True):
            text = rust_value(value)
            out.append(f"        {field}: {'None' if value is None else f'Some({text})' if none else text},")
        out.append("    },")
    return [*out, "];", ""]


TUPLE_ARGS_WIDTH = 60  # rustfmt's fn_call_width for a tuple of table cells
ARRAY_WIDTH = 60  # rustfmt's array_width: an array literal wider than this goes one item per line
ALIAS_WIDTH = 100  # rustfmt's max_width for a row type alias
# rustfmt packs a list of values this long or shorter several to a line (short_array_element_width_threshold).
SHORT_VALUE = 10
TUPLE_WIDTH = 60  # rustfmt's fn_call_width: a tuple type wider than this breaks one item per line


def tuple_lines(cells: list[str], head: str, tail: str) -> list[str]:
    """Return a tuple as rustfmt lays it out: one line when its items fit TUPLE_ARGS_WIDTH, else one per line."""
    args = ", ".join(cells)
    if len(args) <= TUPLE_ARGS_WIDTH:
        return [f"{head}({args}){tail}"]
    return [f"{head}(", *(f"        {c}," for c in cells), f"    ){tail}"]


def rust_type(table: RowTable, i: int, *, none: bool) -> str:
    """Return the Rust type of a column: a text, a list of texts (a slice), each optional when a cell is absent."""
    base = "&'static [&'static str]" if is_list_column(table, i) else "&'static str"
    return f"Option<{base}>" if none else base


def rust_value(value: str | list[str] | None) -> str:
    """Return a cell as a Rust literal: a text, or a slice of texts."""
    if isinstance(value, list):
        return "&[" + ", ".join(json.dumps(x, ensure_ascii=False) for x in value) + "]"
    return json.dumps(value, ensure_ascii=False)


def cell_lines(value: str | list[str] | None, *, none: bool) -> list[str]:
    """Return a cell of a large table as rustfmt lays it out in a tuple that runs one cell per line.

    An array wider than ARRAY_WIDTH runs one item per line, at the depth of a tuple cell, unless it holds one
    item: rustfmt keeps that on the `&[` line. Its item lines are not broken when the cell is wrapped in Some,
    which no table has yet.
    """
    if value is None:
        return ["None"]
    text = rust_value(value)
    if isinstance(value, list) and len(value) > 1 and len(text) > ARRAY_WIDTH and not none:
        return ["&[", *(f"            {json.dumps(x, ensure_ascii=False)}," for x in value), "        ]"]
    return [f"Some({text})" if none else text]


def large_table(name: str, table: RowTable) -> str:
    """Return the module of a large table: a row type and a static slice of its tuples, read by one domain."""
    nullable = [any(row[i] is None for row in table.rows) for i in range(len(table.columns))]
    types = [rust_type(table, i, none=none) for i, none in enumerate(nullable)]
    row = f"{names.pascal(name.lower())}Row"

    if len(types) == 1:  # a one-column row is a bare value, not a 1-tuple: "(x)" is a parenthesised type or value
        body: list[str] = [f"    {' '.join(cell_lines(r[0], none=nullable[0]))}," for r in table.rows]
        alias = [f"pub type {row} = {types[0]};"]
    else:
        body = []
        for r in table.rows:
            cells = [cell_lines(v, none=n) for v, n in zip(r, nullable, strict=True)]
            if len(", ".join(c[0] for c in cells)) <= TUPLE_ARGS_WIDTH and all(len(c) == 1 for c in cells):
                body.append(f"    ({', '.join(c[0] for c in cells)}),")
                continue
            body.append("    (")
            for lines in cells:
                body.append(f"        {lines[0]}")
                body.extend(lines[1:])
                body[-1] += ","
            body.append("    ),")
        inner = ", ".join(types)
        one = f"pub type {row} = ({inner});"
        wide = len(one) > ALIAS_WIDTH or len(inner) > TUPLE_WIDTH
        alias = [f"pub type {row} = (", *(f"    {t}," for t in types), ");"] if wide else [one]
    return "\n".join(
        [
            f"// {HEADER}",
            "",
            f"/// One row of [`{name}`]: ({', '.join(table.columns)}) ({table.rule}).",
            *alias,
            "",
            f"/// {table.rule}.",
            # rustfmt packs values of 10 characters or less several to a line (short_array_element_width_threshold):
            # a table of those keeps one value per line only under rustfmt::skip.
            *(
                ["#[rustfmt::skip]"]
                if len(types) == 1 and all(len(b.strip().removesuffix(",")) <= SHORT_VALUE for b in body)
                else []
            ),
            f"pub static {name}: &[{row}] = &[",
            *body,
            "];",
            "",
        ]
    )


def rs_value(v: str | list[str]) -> str:
    """Return one data value as a Rust literal: a string, or a slice of strings."""
    if isinstance(v, list):
        return "&[" + ", ".join(json.dumps(x, ensure_ascii=False) for x in v) + "]"
    return json.dumps(v, ensure_ascii=False)


def data_files(domains: list[Domain]) -> dict[str, str]:
    """Return generated_data.rs with every small table (contract-format section 5), and a module per large one."""
    files: dict[str, str] = {}
    out = [f"// {HEADER}", ""]
    for d in domains:
        for key, table in d.tables.items():
            ident = f"{names.camel(d.id)}{names.pascal(key)}"
            name = names.upper_snake(ident)
            if isinstance(table, KeyTable):
                out += key_table(name, table)
            elif table.large:
                files[f"{CORE}/generated_{names.snake(ident)}.rs"] = large_table(name, table)
            else:
                out += row_table(name, names.pascal(ident), table)
    return {**files, f"{CORE}/generated_data.rs": "\n".join(out)}


def use_lines(crate: str, items: list[str]) -> list[str]:
    """Return the use lines of one crate; a single item is not wrapped in braces (rustfmt style)."""
    return [f"use {crate}::{items[0]};"] if len(items) == 1 else use(crate, items)


def pin_file(d: Domain) -> str:
    """Return the pins of one area. It imports only what its own signatures name, so no import is unused."""
    m = module_of(d)
    fallible = any(f.can_fail for f in d.functions)
    if d.package == "apis":
        items = [
            *(["ApiError"] if fallible else []),
            *(["ClientOptions"] if any(f.options for f in d.functions) else []),
            *([] if d.split == "apis" else [m]),  # the apis half of a split domain names its full path (DEC-3)
        ]
    else:
        items = [*(["Error"] if fallible else []), m]
    alias = ["type Called<T> = Result<T, ApiError>;", ""] if d.package == "apis" and fallible else []
    return "\n".join(
        [
            f"// {HEADER}",
            "// Signature pins: the public API must match the spec signatures.",
            "",
            *use_lines(CRATES[d.package], items),
            "",
            *alias,
            *pins(d),
            "",
        ]
    )


def index_file(areas: list[Domain]) -> str:
    """Return the index of the pins: one module per area, so an area added touches one line here."""
    return "\n".join(
        [
            f"// {HEADER}",
            "// Signature pins: one module per area, in the files beside this one.",
            "",
            *(f"mod {name};" for name in sorted(area_of(d) for d in areas)),
            "",
        ]
    )


def render(domains: list[Domain]) -> dict[str, str]:
    """Render the pins of each area and their index, and the core data tables."""
    areas = [d for d in domains if d.functions]
    files = {f"{AREAS}/{area_of(d)}.rs": pin_file(d) for d in areas}
    return {OUT: index_file(areas), **files, **data_files(domains)}
