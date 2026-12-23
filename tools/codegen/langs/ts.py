"""TypeScript backend: eval dispatch, signature pins and data tables for packages/ts (C-NAME-1, C-SIG).

Writes src/generated/ of each package (core in packages/ts, apis in packages/ts/apis): registry/<domain>.ts
(function id -> native call with JSON adapters) joined by registry.ts, pins/<domain>.ts (every public signature,
and every options literal, checked by tsc), and for core data.ts plus one module per large table. One file per
domain keeps two pull requests that add different domains out of each other's files. Hand-written domain
code is not generated.
The output must pass `biome format`, so a line over 100 columns is broken the way Biome breaks it.
"""

import json
import re

from tools.codegen import model, names

ROOTS = {"core": "packages/ts/src", "apis": "packages/ts/apis/src"}
WIDTH = 100
SCALARS = {
    "string": "string",
    "bool": "boolean",
    "int": "number",
    "decimal": "string",
    "date": "string",
    "uf": "string",
}


def ts_type(t: str, d: model.Domain) -> str:
    """Return the TypeScript type of a contract type, in the domain's namespace."""
    if t in SCALARS:
        return SCALARS[t]
    if (item := model.inner(t, "list")) is not None:
        return f"readonly {ts_type(item, d)}[]"
    if (item := model.inner(t, "optional")) is not None:
        return f"{ts_type(item, d)} | null"
    if (name := model.record_name(t)) is not None:
        return f"{ns(d)}.{name}"
    msg = f"ts backend: no TypeScript type for {t} in {d.id}"
    raise SystemExit(msg)


def return_type(d: model.Domain, f: model.Function) -> str:
    """Return the TypeScript return type: a Promise for a network function (C-NET-1)."""
    plain = ts_type(f.returns, d)
    return f"Promise<{plain}>" if f.kind == "network" else plain


def ns(d: model.Domain) -> str:
    """Return the namespace a domain is imported as."""
    return names.camel(d.id)


CLIENT_KEYS = {"baseUrl", "timeout", "userAgent"}


def options_type(d: model.Domain, f: model.Function) -> str:
    """Return the TypeScript type of a function's options.

    The clients share ClientOptions. A client call with an option of its own has its own type,
    which extends it (C-NET-5).
    """
    own = {o.name for o in f.options} - CLIENT_KEYS
    if d.package == "apis" and not own:
        return "ClientOptions"
    return f"{ns(d)}.{names.pascal(f.op)}Options"


def fit(head: str, items: list[str], tail: str, pad: str = "") -> list[str]:
    """Return `head items tail` on one line, or one item per line when it is wider than WIDTH."""
    one = f"{head}{pad}{', '.join(items)}{pad}{tail}"
    return [one] if len(one) <= WIDTH else [head, *(f"  {x}," for x in items), tail]


def wrap(head: str, value: str, pad: str = "") -> list[str]:
    """Return `head value` on one line, or the value on its own line when they are wider than WIDTH."""
    one = f"{head} {value}"
    return [one] if len(one) <= WIDTH else [head, f"{pad}  {value}"]


def arrow_params(f: model.Function) -> str:
    """Return the arrow parameters a registry entry needs, so tsc's noUnusedParameters stays quiet."""
    a = "a" if f.params else ("_a" if f.options else "")
    parts = [x for x in (a, "o" if f.options else "") if x]
    return f"({', '.join(parts)})"


def registry_entry(d: model.Domain, f: model.Function) -> list[str]:
    """Return one registry entry: the number of arguments, the option names (C-OPT-1) and the native call."""
    args = [f"a[{i}] as {ts_type(p['type'], d)}" for i, p in enumerate(f.params)]
    if f.options:
        args.append(f"o as {options_type(d, f)}")
    return [
        f'  "{f.id}": {{',
        f"    params: {len(f.params)},",
        f"    options: [{', '.join(json.dumps(o.name) for o in f.options)}],",
        *call_lines(f"    call: {arrow_params(f)} =>", f"{ns(d)}.{f.op}", args),
        "  },",
    ]


def call_lines(head: str, callee: str, args: list[str]) -> list[str]:
    """Return a registry call: on the head line, on its own line, or with one argument per line, as Biome breaks it."""
    one = f"{head} {callee}({', '.join(args)}),"
    if len(one) <= WIDTH:
        return [one]
    body = f"      {callee}({', '.join(args)}),"
    if len(body) <= WIDTH:
        return [head, body]
    return [head, f"      {callee}(", *(f"        {a}," for a in args), "      ),"]


def domain_imports(domains: list[model.Domain], up: str = "..") -> list[str]:
    """Return the import of each domain, and of the options type the clients share."""
    out = [f'import * as {ns(d)} from "{up}/domains/{d.id}.js";' for d in domains]
    return [*out, f'import type {{ ClientOptions }} from "{up}/http.js";'] if domains[0].package == "apis" else out


def registry_area(d: model.Domain) -> str:
    """Return registry/<domain>.ts: the entries of one domain, so two new domains never touch the same file."""
    entries = [line for f in d.functions for line in registry_entry(d, f)]
    return "\n".join(
        [
            f"// {model.HEADER}",
            *domain_imports([d], "../.."),
            'import type { Entry } from "../registry.js";',
            "",
            "export const entries: Readonly<Record<string, Entry>> = {",
            *entries,
            "};",
            "",
        ]
    )


def registry(domains: list[model.Domain]) -> str:
    """Return registry.ts: function id -> declared option names and native call, joined from one file per domain."""
    return "\n".join(
        [
            f"// {model.HEADER}",
            *(f'import {{ entries as {ns(d)} }} from "./registry/{d.id}.js";' for d in domains),
            "",
            "/** One function: its number of arguments, its option names (another key is refused) and its call. */",
            "export interface Entry {",
            "  params: number;",
            "  options: readonly string[];",
            "  call: (a: readonly unknown[], o: unknown) => unknown;",
            "}",
            "",
            "export const registry: Readonly<Record<string, Entry>> = {",
            *(f"  ...{ns(d)}," for d in domains),
            "};",
            "",
        ]
    )


def option_literal(o: model.Option) -> str | None:
    """Return one field of the options literal, or None for an option whose default is absence."""
    if o.default is None:
        return None
    # C-NET-2: the contract counts a timeout in seconds, TypeScript in milliseconds.
    value = o.default * 1000 if o.name == "timeout" and isinstance(o.default, int) else o.default
    return f"{o.name}: {f'{value:_}' if isinstance(value, int) and value > 1 else json.dumps(value)}"


def pins(d: model.Domain, f: model.Function) -> list[str]:
    """Return the signature pin of one function, and its options literal when it has options."""
    stem = names.pascal(d.id) + names.pascal(f.op)
    params = [f"{p['name']}: {ts_type(p['type'], d)}" for p in f.params]
    if f.options:
        params.append(f"options?: {options_type(d, f)}")
    alias = f"Pin{stem}"
    out = [
        *fit(f"type {alias} = (", params, f") => {return_type(d, f)};"),
        *wrap(f"export const pin{stem}: {alias} =", f"{ns(d)}.{f.op};"),
    ]
    if f.options:
        fields = [x for o in f.options if (x := option_literal(o)) is not None]
        head = f"export const opts{stem}: {options_type(d, f)} = {{"
        out += fit(head, fields, "};", pad=" ") if fields else [f"{head}}};"]
    return out


def pin_file(d: model.Domain) -> str:
    """Return pins/<domain>.ts: every public signature of one domain, checked by tsc. tsc finds the files itself."""
    body = [line for f in d.functions for line in pins(d, f)]
    return "\n".join([f"// {model.HEADER}", *domain_imports([d], "../.."), "", *body, ""])


def object_key(k: str) -> str:
    """Return an object key the way Biome quotes it: bare when it is an identifier, else quoted."""
    return k if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", k) else json.dumps(k)


def key_table(name: str, table: model.KeyTable) -> list[str]:
    """Return a table read by key, as an object, and the type of its keys."""
    kind = "readonly string[]" if any(isinstance(v, list) for v in table.values.values()) else "string"
    return [
        f"// {table.rule}",
        f"export const {name} = {{",
        *(f"  {object_key(k)}: {json.dumps(v, ensure_ascii=False)}," for k, v in table.values.items()),
        f"}} as const satisfies Readonly<Record<string, {kind}>>;",
        f"export type {names.pascal(name)}Key = keyof typeof {name};",
        "",
    ]


def column_types(table: model.RowTable) -> list[tuple[str, str]]:
    """Return each column with its type: a column with an absent cell can be null."""
    nullable = [any(row[i] is None for row in table.rows) for i in range(len(table.columns))]
    types = ["readonly string[]" if model.is_list_column(table, i) else "string" for i in range(len(table.columns))]
    return [(c, f"{t} | null" if n else t) for c, t, n in zip(table.columns, types, nullable, strict=True)]


def row_table(name: str, table: model.RowTable) -> list[str]:
    """Return a table of rows, one object per row, and the type of a row."""
    row = f"{names.pascal(name)}Row"
    out = [f"/** One row of `{name}` ({table.rule}). */", f"export interface {row} {{"]
    out += [f"  readonly {c}: {t};" for c, t in column_types(table)]
    out += ["}", f"export const {name}: readonly {row}[] = ["]
    for cells in table.rows:
        fields = zip(table.columns, cells, strict=True)
        out += ["  {", *(f"    {c}: {json.dumps(v, ensure_ascii=False)}," for c, v in fields), "  },"]
    return [*out, "];", ""]


# Biome caps a file at 1 MiB, so a large table of more text than this is split into parts of about this size.
TABLE_CHARS = 400_000


def literal(v: str | list[str] | None) -> str:
    """Return a TS literal the way Biome quotes it: single quotes for text with a double quote and no single quote."""
    if isinstance(v, str) and '"' in v and "'" not in v:
        return "'" + v.replace("\\", "\\\\") + "'"
    return json.dumps(v, ensure_ascii=False)


def row_lines(cells: list[str | list[str] | None]) -> list[str]:
    """Return one row of a large table: one line when it fits WIDTH, else one cell per line, as Biome breaks it."""
    vals = [literal(v) for v in cells]
    one = f"  [{', '.join(vals)}],"
    return [one] if len(one) <= WIDTH else ["  [", *(f"    {v}," for v in vals), "  ],"]


def table_module(name: str, table: model.RowTable, body: list[str], imports: list[str]) -> str:
    """Return a module with one exported array, typed by its columns. An over-wide annotation becomes a row alias."""
    row_type = f"readonly [{', '.join(t for _, t in column_types(table))}]"
    head = f"export const {name}: readonly ({row_type})[] = ["
    alias: list[str] = []
    if len(head) > WIDTH:
        alias = [f"type {names.pascal(name)}Row = {row_type};"]
        head = f"export const {name}: readonly {names.pascal(name)}Row[] = ["
    return "\n".join(
        [
            f"// {model.HEADER}",
            *imports,
            f"/** Each row is [{', '.join(table.columns)}] ({table.rule}). */",
            *alias,
            head,
            *body,
            "];",
            "",
        ]
    )


def table_parts(table: model.RowTable) -> list[list[list[str | list[str] | None]]]:
    """Split the rows of a large table into parts of about TABLE_CHARS characters each (one part when it is small)."""
    parts: list[list[list[str | list[str] | None]]] = [[]]
    size = 0
    for cells in table.rows:
        n = sum(len(line) + 1 for line in row_lines(cells))
        if parts[-1] and size + n > TABLE_CHARS:
            parts.append([])
            size = 0
        parts[-1].append(cells)
        size += n
    return parts


def large_table(name: str, table: model.RowTable, root: str) -> dict[str, str]:
    """Return the module(s) of a large table, loaded only by the domain that reads it.

    A table of more than one part is split into `<name>Part<n>` modules, and `<name>` joins them in order, so no
    file is over Biome's limit. The joined form is always wrapped: it only fits one line for a single part.
    """
    parts = table_parts(table)
    if len(parts) == 1:
        rows = [line for cells in table.rows for line in row_lines(cells)]
        return {f"{root}/{name}.ts": table_module(name, table, rows, [])}
    names_ = [f"{name}Part{n}" for n in range(len(parts))]
    files = {
        f"{root}/{part}.ts": table_module(part, table, [line for cells in rows for line in row_lines(cells)], [])
        for part, rows in zip(names_, parts, strict=True)
    }
    imports = [f'import {{ {part} }} from "./{part}.js";' for part in names_]
    files[f"{root}/{name}.ts"] = table_module(name, table, [f"  ...{p}," for p in names_], imports)
    return files


def data_files(domains: list[model.Domain]) -> dict[str, str]:
    """Return data.ts with every small table, and one module per large table."""
    out = [f"// {model.HEADER}", ""]
    files: dict[str, str] = {}
    for d in domains:
        for key, table in d.tables.items():
            name = f"{names.camel(d.id)}{names.pascal(key)}"
            if isinstance(table, model.KeyTable):
                out += key_table(name, table)
            elif table.large:
                files.update(large_table(name, table, f"{ROOTS[d.package]}/generated"))
            else:
                out += row_table(name, table)
    return {**files, f"{ROOTS['core']}/generated/data.ts": "\n".join(out)}


def render(domains: list[model.Domain]) -> dict[str, str]:
    """Render the generated files of both TypeScript packages: one registry and one pins file per domain."""
    files = data_files(domains)
    for package, root in ROOTS.items():
        own = [d for d in domains if d.package == package and d.functions]
        files[f"{root}/generated/registry.ts"] = registry(own)
        for d in own:
            files[f"{root}/generated/registry/{d.id}.ts"] = registry_area(d)
            files[f"{root}/generated/pins/{d.id}.ts"] = pin_file(d)
    return files
