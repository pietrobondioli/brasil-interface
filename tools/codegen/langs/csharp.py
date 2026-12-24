"""C# backend: eval dispatch, signature pins and data tables for packages/csharp (conventions C-NAME-1, C-SIG).

Writes, for both NuGet packages, the eval project's files: Generated.g.cs, the index of the request -> call
registry, joined from Generated.<Area>.g.cs, one file per domain. Pins.<Area>.g.cs holds one delegate per
public signature of the domain (the compiler checks each library method against the contract), as partial
fields of Pins. For the core one it writes Data.g.cs, and one file per large table, in the library. The
library in src/ and the JSON readers of the eval (Args.cs) are hand-written.
"""

import json
from dataclasses import dataclass

from tools.codegen import model, names


@dataclass(frozen=True)
class Package:
    """The namespace of a package, and the folders of its library and its eval. Clients are async (C-NET-1)."""

    ns: str
    lib: str
    eval: str
    is_async: bool


PACKAGES = {
    "core": Package(
        "BrasilInterface",
        "packages/csharp/src/BrasilInterface",
        "packages/csharp/eval/BrasilInterface.Eval",
        is_async=False,
    ),
    "apis": Package(
        "BrasilInterface.Apis",
        "packages/csharp/apis/src/BrasilInterface.Apis",
        "packages/csharp/apis/eval/BrasilInterface.Apis.Eval",
        is_async=True,
    ),
}
SCALARS = {"string": "string", "bool": "bool", "decimal": "string", "date": "string", "uf": "string", "int": "long"}
CLIENT_OPTIONS = "ClientOptions"
CLIENT_KEYS = {"baseUrl", "timeout", "userAgent"}
# The rule of a uf argument or option that is not text: C-NORM-9 (DEC-333), or the domain's own.
UF_RULES = {"state": "state.R5"}


def owner(d: model.Domain) -> str:
    """Return the C# class of a domain."""
    return names.module("csharp", d.id)


def cs_type(t: str) -> str:
    """Return the C# type of a result."""
    if t in SCALARS:
        return SCALARS[t]
    item = model.inner(t, "list")
    if item is not None:
        return f"IReadOnlyList<{cs_type(item)}>"
    item = model.inner(t, "optional")
    if item is not None:
        return f"{cs_type(item)}?"
    name = model.record_name(t)
    if name is None:
        msg = f"csharp backend: no C# type for {t}"
        raise SystemExit(msg)
    return name


def param_type(t: str) -> str:
    """Return the parameter type. References are nullable: null is a value the library must answer (C-NORM-1)."""
    return cs_type(t) if t in {"int", "bool"} else f"{cs_type(t)}?"


def method(p: Package, f: model.Function) -> str:
    """Return the C# method name: a client's ends in Async (C-NET-1)."""
    return names.pascal(f.op) + ("Async" if p.is_async else "")


def options_type(p: Package, d: model.Domain, f: model.Function) -> str:
    """Return the options record for a function.

    A client call whose options are only the client options takes ClientOptions. One with an option of its own has a
    record nested in its domain class, which extends ClientOptions (C-NET-5, DEC-95).
    """
    own = {o.name for o in f.options} - CLIENT_KEYS
    if p.is_async and not own:
        return CLIENT_OPTIONS
    return f"{owner(d)}.{names.pascal(f.op)}Options"


def option_init(o: model.Option) -> str:
    """Return an init property of the options record, read from the request (the default is the contract default)."""
    prop = names.pascal(o.name)
    if o.type == "bool":
        return f'{prop} = Args.Flag(r, "{o.name}", {str(o.default).lower()})'
    if o.enum_values:
        return f'{prop} = Args.Choice<{names.pascal(o.name)}>(r, "{o.name}", "{o.default}")'
    if o.name == "uf":
        return f'{prop} = Args.Text(r, "uf", "C-NORM-9")'
    if o.type == "int":
        return f'{prop} = Args.Seconds(r, "{o.name}", {o.default})'
    if o.name == "baseUrl":
        # A URL is a System.Uri in .NET (CA1056).
        return f'{prop} = Args.Url(r, "{o.name}")'
    return f'{prop} = Args.Text(r, "{o.name}")'


def argument(d: model.Domain, x: model.Param, i: int) -> str:
    """Return the expression that reads argument i. A uf that is not text gives the rule of its domain (DEC-333)."""
    record = model.record_name(x["type"])
    if record is not None:
        return f"Args.Record<{record}>(r, {i})"
    if x["name"] == "uf":
        return f'Args.UfArg(r, {i}, "{UF_RULES.get(d.id, "C-NORM-9")}")'
    return f"Args.{'Whole' if x['type'] == 'int' else 'Str'}(r, {i})"


def entry(p: Package, d: model.Domain, f: model.Function) -> str:
    """Return the registry entry of one function. The options are read before the arguments (DEC-331)."""
    args = [argument(d, x, i) for i, x in enumerate(f.params)]
    setup: list[str] = []
    if f.options:
        setup = [f"var options = new {options_type(p, d, f)} {{ {', '.join(option_init(o) for o in f.options)} }};"]
        args.append("options")
    invoke = f"{owner(d)}.{method(p, f)}({', '.join(args)})"
    if p.is_async:
        invoke = f"await {invoke}.ConfigureAwait(false)"
    head = "async r" if p.is_async else "r"
    if not setup:
        return f'            ["{f.id}"] = {head} => {invoke},'
    return "\n".join(
        [
            f'            ["{f.id}"] = {head} =>',
            "            {",
            *(f"                {line}" for line in setup),
            f"                return {invoke};",
            "            },",
        ]
    )


def pins(p: Package, d: model.Domain, f: model.Function) -> list[tuple[str, str]]:
    """Return a delegate and its field for each overload: the one without options, and the one with them if any."""
    params = [f"{param_type(x['type'])} {names.camel(x['name'])}" for x in f.params]
    returns = f"Task<{cs_type(f.returns)}>" if p.is_async else cs_type(f.returns)
    overloads = {"": params}
    if f.options:
        overloads["WithOptions"] = [*params, f"{options_type(p, d, f)}? options"]
    out: list[tuple[str, str]] = []
    for suffix, signature in overloads.items():
        name = owner(d) + names.pascal(f.op) + suffix
        field = f"    internal static readonly Pin{name} {name} = {owner(d)}.{method(p, f)};"
        out.append((f"internal delegate {returns} Pin{name}({', '.join(signature)});", field))
    return out


def declared_options(functions: list[tuple[model.Domain, model.Function]]) -> list[str]:
    """Return the option names each function declares, sorted by id. The eval refuses any other key (C-OPT-1)."""
    return [
        "    // The option names each function declares: any other key is invalid_argument (C-OPT-1).",
        "    internal static readonly IReadOnlyDictionary<string, IReadOnlyList<string>> DeclaredOptions =",
        "        new Dictionary<string, IReadOnlyList<string>>",
        "        {",
        *(
            f"            [{cs_value(f.id)}] = {cs_value(sorted(o.name for o in f.options))},"
            for _, f in sorted(functions, key=lambda pair: pair[1].id)
        ),
        "        };",
        "",
    ]


def param_names(functions: list[tuple[model.Domain, model.Function]]) -> list[str]:
    """Return the arguments of each function, in order, sorted by id."""
    return [
        "    // The arguments of each function, in order.",
        "    internal static readonly IReadOnlyDictionary<string, IReadOnlyList<string>> Params =",
        "        new Dictionary<string, IReadOnlyList<string>>",
        "        {",
        *(
            f"            [{cs_value(f.id)}] = {cs_value([x['name'] for x in f.params])},"
            for _, f in sorted(functions, key=lambda pair: pair[1].id)
        ),
        "        };",
        "",
    ]


def args_lines(items: list[str]) -> list[str]:
    """Return one argument per line, with a comma after each but the last."""
    return [f"            {x}{',' if i < len(items) - 1 else ''}" for i, x in enumerate(items)]


def area_registry(p: Package, d: model.Domain) -> str:
    """Return Generated.<Area>.g.cs: the request registry of one domain, by request id."""
    functions = [(d, f) for f in d.functions]
    result = "Task<object?>" if p.is_async else "object?"
    lines = [
        f"// {model.HEADER}",
        "#nullable enable",
        "",
        "using System;",
        "using System.Collections.Generic;",
        "using System.Text.Json;",
        *(["using System.Threading.Tasks;"] if p.is_async else []),
        f"using {p.ns};",
        "",
        f"namespace {p.ns}.Eval;",
        "",
        f"// Request id -> call for the {d.id} functions. Joined by Registry (Generated.g.cs).",
        f"internal static class {owner(d)}Registry",
        "{",
        *declared_options(functions),
        *param_names(functions),
        f"    internal static readonly IReadOnlyDictionary<string, Func<JsonElement, {result}>> Calls =",
        f"        new Dictionary<string, Func<JsonElement, {result}>>",
        "        {",
        *(entry(p, d, f) for _, f in functions),
        "        };",
        "}",
        "",
    ]
    return "\n".join(lines)


def area_pins(p: Package, d: model.Domain) -> str:
    """Return Pins.<Area>.g.cs: the delegates and the pin fields of one domain."""
    pinned = [pin for f in d.functions for pin in pins(p, d, f)]
    lines = [
        f"// {model.HEADER}",
        "#nullable enable",
        "",
        "using System.Collections.Generic;",
        *(["using System.Threading.Tasks;"] if p.is_async else []),
        f"using {p.ns};",
        "",
        f"namespace {p.ns}.Eval;",
        "",
        "// Signature pins: each delegate matches one public method of the library, so a drift in the",
        "// library fails to compile here.",
        *(delegate for delegate, _ in pinned),
        "",
        "internal static partial class Pins",
        "{",
        *(field for _, field in pinned),
        "}",
        "",
    ]
    return "\n".join(lines)


def index_file(p: Package, areas: list[model.Domain]) -> str:
    """Return Generated.g.cs: the request registry, joined from one registry per domain."""
    result = "Task<object?>" if p.is_async else "object?"
    lines = [
        f"// {model.HEADER}",
        "#nullable enable",
        "",
        "using System;",
        "using System.Collections.Generic;",
        "using System.Linq;",
        "using System.Text.Json;",
        *(["using System.Threading.Tasks;"] if p.is_async else []),
        "",
        f"namespace {p.ns}.Eval;",
        "",
        "// Request id -> call. Only the library error type becomes `error` (see Program.cs).",
        "internal static class Registry",
        "{",
        "    // The option names each function declares: any other key is invalid_argument (C-OPT-1).",
        "    internal static readonly IReadOnlyDictionary<string, IReadOnlyList<string>> DeclaredOptions =",
        "        Merge<IReadOnlyList<string>>(",
        *args_lines([f"{owner(d)}Registry.DeclaredOptions" for d in areas]),
        "        );",
        "",
        "    // The arguments of each function, in order.",
        "    internal static readonly IReadOnlyDictionary<string, IReadOnlyList<string>> Params =",
        "        Merge<IReadOnlyList<string>>(",
        *args_lines([f"{owner(d)}Registry.Params" for d in areas]),
        "        );",
        "",
        f"    internal static readonly IReadOnlyDictionary<string, Func<JsonElement, {result}>> Calls =",
        f"        Merge<Func<JsonElement, {result}>>(",
        *args_lines([f"{owner(d)}Registry.Calls" for d in areas]),
        "        );",
        "",
        "    private static IReadOnlyDictionary<string, T> Merge<T>(params IReadOnlyDictionary<string, T>[] areas) =>",
        "        areas.SelectMany(area => area).ToDictionary(entry => entry.Key, entry => entry.Value);",
        "}",
        "",
    ]
    return "\n".join(lines)


def cs_value(v: str | list[str] | None) -> str:
    """Return a table value as a C# literal: a string, an array of strings, or null."""
    if isinstance(v, list):
        return f"[{', '.join(cs_value(x) for x in v)}]"
    return "null" if v is None else json.dumps(v, ensure_ascii=False)


def key_table(name: str, table: model.KeyTable) -> list[str]:
    """Return a table read by key as a dictionary."""
    lists = any(isinstance(v, list) for v in table.values.values())
    typ = "IReadOnlyList<string>" if lists else "string"
    return [
        f"    // {table.rule}",
        f"    internal static readonly IReadOnlyDictionary<string, {typ}> {name} =",
        f"        new Dictionary<string, {typ}>",
        "        {",
        *(f"            [{cs_value(k)}] = {cs_value(v)}," for k, v in table.values.items()),
        "        };",
        "",
    ]


def row_table(name: str, table: model.RowTable) -> list[str]:
    """Return a table of rows as a list of `<name>Row`. An absent cell is null."""
    return [
        f"    // {table.rule}",
        f"    internal static readonly IReadOnlyList<{name}Row> {name} =",
        "    [",
        *(f"        new({', '.join(cs_value(c) for c in r)})," for r in table.rows),
        "    ];",
        "",
    ]


def row_record(name: str, table: model.RowTable) -> str:
    """Return the record of one row of a table."""
    fields: list[str] = []
    for i, column in enumerate(table.columns):
        absent = any(r[i] is None for r in table.rows)
        fields.append(f"string{'?' if absent else ''} {names.pascal(column)}")
    return f"internal sealed record {name}Row({', '.join(fields)});"


def large_table(name: str, table: model.RowTable) -> list[str]:
    """Return a large table as text, one row per line and `|` between cells. Its domain splits it on first use."""
    return [
        f"    // {table.rule}: {', '.join(table.columns)}",
        f'    internal const string {name} = """',
        *(f"        {'|'.join(model.cell_text(c) for c in r)}" for r in table.rows),
        '        """;',
        "",
    ]


def data_file(p: Package, cls: str, body: list[str], records: list[str]) -> str:
    """Return a file with one static class of tables."""
    doc = "Data tables from the contracts `data` blocks (generated, see tools/codegen/langs/csharp.py)."
    return "\n".join(
        [
            f"// {model.HEADER}",
            "#nullable enable",
            "",
            f"namespace {p.ns};",
            "",
            *(line for r in records for line in [r, ""]),
            f"/// <summary>{doc}</summary>",
            f"internal static class {cls}",
            "{",
            *body[:-1],
            "}",
            "",
        ]
    )


def data(p: Package, domains: list[model.Domain]) -> dict[str, str]:
    """Return Data.g.cs, and one file per large table (C-VER-3)."""
    small: list[str] = []
    records: list[str] = []
    out: dict[str, str] = {}
    for d in domains:
        for key, table in d.tables.items():
            name = names.pascal(d.id) + names.pascal(key)
            if isinstance(table, model.KeyTable):
                small += key_table(name, table)
            elif table.large:
                out[f"{name}Data.g.cs"] = data_file(p, f"{name}Data", large_table("Rows", table), [])
            else:
                records.append(row_record(name, table))
                small += row_table(name, table)
    return {"Data.g.cs": data_file(p, "Data", small, records), **out}


def render(domains: list[model.Domain]) -> dict[str, str]:
    """Return the generated C# files of both packages, by repo path."""
    out: dict[str, str] = {}
    for package, p in PACKAGES.items():
        own = [d for d in domains if d.package == package]
        areas = [d for d in own if d.functions]
        out[f"{p.eval}/Generated.g.cs"] = index_file(p, areas)
        for d in areas:
            out[f"{p.eval}/Generated.{owner(d)}.g.cs"] = area_registry(p, d)
            out[f"{p.eval}/Pins.{owner(d)}.g.cs"] = area_pins(p, d)
        if any(d.tables for d in own):
            out.update({f"{p.lib}/{name}": text for name, text in data(p, own).items()})
    return out
