"""TypeScript backend: eval dispatch, signature pins and data tables for packages/ts (C-NAME-1, C-SIG).

Writes src/generated/ of each package (core in packages/ts, apis in packages/ts/apis): registry.ts (function
id -> native call with JSON adapters), pins.ts (every public signature, and every options literal, checked by
tsc), and for core data.ts plus one module per large table. Hand-written domain code is not generated.
The output must pass `biome format`, so a line over 100 columns is broken the way Biome breaks it.
"""

import json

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
    """Return one registry entry: the declared option names (C-OPT-1) and the native call."""
    args = [f"a[{i}] as {ts_type(p['type'], d)}" for i, p in enumerate(f.params)]
    if f.options:
        args.append(f"o as {options_type(d, f)}")
    return [
        f'  "{f.id}": {{',
        f"    options: [{', '.join(json.dumps(o.name) for o in f.options)}],",
        *wrap(f"    call: {arrow_params(f)} =>", f"{ns(d)}.{f.op}({', '.join(args)}),", pad="    "),
        "  },",
    ]


def domain_imports(domains: list[model.Domain]) -> list[str]:
    """Return the import of each domain, and of the options type the clients share."""
    out = [f'import * as {ns(d)} from "../domains/{d.id}.js";' for d in domains]
    return [*out, 'import type { ClientOptions } from "../http.js";'] if domains[0].package == "apis" else out


def registry(domains: list[model.Domain]) -> str:
    """Return registry.ts: function id -> declared option names and native call."""
    imports = domain_imports(domains)
    entries = [line for d in domains for f in d.functions for line in registry_entry(d, f)]
    return "\n".join(
        [
            f"// {model.HEADER}",
            *imports,
            "",
            "/** One function: the option names it declares (any other key is invalid_argument) and its call. */",
            "interface Entry {",
            "  options: readonly string[];",
            "  call: (a: readonly unknown[], o: unknown) => unknown;",
            "}",
            "",
            "export const registry: Readonly<Record<string, Entry>> = {",
            *entries,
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


def pin_file(domains: list[model.Domain]) -> str:
    """Return pins.ts: every public signature, checked by tsc."""
    imports = domain_imports(domains)
    body = [line for d in domains for f in d.functions for line in pins(d, f)]
    return "\n".join([f"// {model.HEADER}", *imports, "", *body, ""])


def key_table(name: str, table: model.KeyTable) -> list[str]:
    """Return a table read by key, as an object, and the type of its keys."""
    kind = "readonly string[]" if any(isinstance(v, list) for v in table.values.values()) else "string"
    return [
        f"// {table.rule}",
        f"export const {name} = {{",
        *(f"  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}," for k, v in table.values.items()),
        f"}} as const satisfies Readonly<Record<string, {kind}>>;",
        f"export type {names.pascal(name)}Key = keyof typeof {name};",
        "",
    ]


def column_types(table: model.RowTable) -> list[tuple[str, str]]:
    """Return each column with its type: a column with an absent cell can be null."""
    nullable = [any(row[i] is None for row in table.rows) for i in range(len(table.columns))]
    return [(c, "string | null" if n else "string") for c, n in zip(table.columns, nullable, strict=True)]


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


def tuple_lines(row: list[str | None]) -> list[str]:
    """Return one row of a large table: on one line, or one cell per line when Biome would break it (WIDTH)."""
    one = f"  {json.dumps(row, ensure_ascii=False)},"
    if len(one) <= WIDTH:
        return [one]
    return ["  [", *(f"    {json.dumps(v, ensure_ascii=False)}," for v in row), "  ],"]


def large_table(name: str, table: model.RowTable) -> str:
    """Return the module of a large table: one tuple per row, loaded only by the domain that reads it."""
    types = ", ".join(t for _, t in column_types(table))
    return "\n".join(
        [
            f"// {model.HEADER}",
            f"/** Each row is [{', '.join(table.columns)}] ({table.rule}). */",
            f"export const {name}: readonly (readonly [{types}])[] = [",
            *(line for row in table.rows for line in tuple_lines(row)),
            "];",
            "",
        ]
    )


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
                files[f"{ROOTS[d.package]}/generated/{name}.ts"] = large_table(name, table)
            else:
                out += row_table(name, table)
    return {**files, f"{ROOTS['core']}/generated/data.ts": "\n".join(out)}


def render(domains: list[model.Domain]) -> dict[str, str]:
    """Render the generated files of both TypeScript packages."""
    files = data_files(domains)
    for package, root in ROOTS.items():
        own = [d for d in domains if d.package == package]
        files[f"{root}/generated/registry.ts"] = registry(own)
        files[f"{root}/generated/pins.ts"] = pin_file(own)
    return files
