"""C# backend: eval dispatch and signature pins for packages/csharp (conventions C-NAME-1, C-SIG).

Writes packages/csharp/eval/BrasilInterface.Eval/Generated.g.cs: one delegate per public signature
(the compiler checks each library method against the contract), and the request -> call registry.
The library in src/ is hand-written and not generated.
"""

import json

from tools.codegen import model, names

OUT = "packages/csharp/eval/BrasilInterface.Eval/Generated.g.cs"
DATA_OUT = "packages/csharp/src/BrasilInterface/Data.g.cs"


def cs_type(t: str) -> str:
    """C# type of a return value (non-null) or of a parameter (see param_type)."""
    if t == "string":
        return "string"
    if t == "bool":
        return "bool"
    if t.startswith("record<"):
        return t[len("record<") : -1]
    raise SystemExit(f"csharp backend: no C# type for {t}")


def param_type(t: str) -> str:
    """Strings are nullable parameters: null is a value the library must answer (C-NORM-1)."""
    return "string?" if t == "string" else cs_type(t)


def option_type(o: model.Option) -> str:
    if o.type == "bool":
        return "bool"
    if o.enum_values:
        return names.pascal(o.name)
    raise SystemExit(f"csharp backend: option type {o.type} has no C# form")


def options_type(d: model.Domain, f: model.Function) -> str:
    """`{Op}Options`, nested in the domain class (`Cpf.FormatOptions`) so two domains can share an op."""
    return f"{owner(d)}.{names.pascal(f.op)}Options"


def option_init(o: model.Option) -> str:
    """An init property of the options record, read from the request (the default is the contract default)."""
    prop = names.pascal(o.name)
    if o.type == "bool":
        return f'{prop} = Args.Flag(r, "{o.name}", {str(o.default).lower()})'
    return f'{prop} = Args.Choice<{option_type(o)}>(r, "{o.name}", "{o.default}")'


def owner(d: model.Domain) -> str:
    return names.pascal(d.id)


def call(d: model.Domain, f: model.Function) -> str:
    args = []
    for i, p in enumerate(f.params):
        if p["type"] != "string":
            raise SystemExit(f"{f.id}: parameter type {p['type']} has no C# form")
        args.append(f"Args.Str(r, {i})")
    if f.options:
        inits = ", ".join(option_init(o) for o in f.options)
        args.append(f"new {options_type(d, f)} {{ {inits} }}")
    return f"{owner(d)}.{names.pascal(f.op)}({', '.join(args)})"


def pin(d: model.Domain, f: model.Function) -> list[str]:
    """A delegate type with the contract signature, and a field that converts the method group to it."""
    stem = owner(d) + names.pascal(f.op)
    params = [f"{param_type(p['type'])} {names.camel(p['name'])}" for p in f.params]
    if f.options:
        params.append(f"{options_type(d, f)} options")
    return [
        f"internal delegate {cs_type(f.returns)} Pin{stem}({', '.join(params)});",
    ]


def pin_field(d: model.Domain, f: model.Function) -> str:
    stem = owner(d) + names.pascal(f.op)
    return f"    internal static readonly Pin{stem} {stem} = {owner(d)}.{names.pascal(f.op)};"


def render_file(domains: list[model.Domain]) -> str:
    functions = [(d, f) for d in domains for f in d.functions]
    lines = [
        f"// {model.HEADER}",
        "#nullable enable",
        "using System;",
        "using System.Collections.Generic;",
        "using System.Text.Json;",
        "using BrasilInterface;",
        "",
        "namespace BrasilInterface.Eval;",
        "",
        "// Signature pins: each delegate matches one public method of the library, so a drift in the",
        "// library fails to compile here.",
    ]
    for d, f in functions:
        lines += pin(d, f)
    lines += ["", "internal static class Pins", "{"]
    lines += [pin_field(d, f) for d, f in functions]
    lines += ["}", "", "// Request id -> call. Only the library error type becomes `error` (see Program.cs)."]
    lines += [
        "internal static class Registry",
        "{",
        "    internal static readonly IReadOnlyDictionary<string, Func<JsonElement, object?>> Calls =",
        "        new Dictionary<string, Func<JsonElement, object?>>",
        "        {",
    ]
    lines += [f'            ["{f.id}"] = r => {call(d, f)},' for d, f in functions]
    lines += ["        };", "}", ""]
    return "\n".join(lines)


def is_list_table(block: dict) -> bool:
    kinds = {isinstance(v, list) for v in block["values"].values()}
    if len(kinds) > 1:
        raise SystemExit("csharp backend: a data table mixes scalar and list values")
    return kinds == {True}


def cs_value(v) -> str:
    if isinstance(v, list):
        return f"[{', '.join(json.dumps(x) for x in v)}]"
    return json.dumps(v)


def data_table(d: model.Domain, key: str, block: dict) -> list[str]:
    """`internal static readonly IReadOnlyDictionary<string, string> VoterIdUfCodes = ...`, with its rule.

    A table of lists (cpfRegions) is `IReadOnlyDictionary<string, IReadOnlyList<string>>`."""
    name = names.pascal(d.id) + names.pascal(key)
    typ = "IReadOnlyList<string>" if is_list_table(block) else "string"
    rows = [f"            [{json.dumps(k)}] = {cs_value(v)}," for k, v in block["values"].items()]
    return [
        f"    // {block['rule']}",
        f"    internal static readonly IReadOnlyDictionary<string, {typ}> {name} =",
        f"        new Dictionary<string, {typ}>",
        "        {",
        *rows,
        "        };",
        "",
    ]


def data_file(domains: list[model.Domain]) -> str:
    """The contract `data` tables, in the library so the hand-written code can read them."""
    body = [line for d in domains for key, block in d.contract.get("data", {}).items() for line in data_table(d, key, block)]
    lines = [
        f"// {model.HEADER}",
        "#nullable enable",
        "",
        "namespace BrasilInterface;",
        "",
        "/// <summary>Data tables from the contracts `data` blocks (generated, see tools/codegen/langs/csharp.py).</summary>",
        "internal static class Data",
        "{",
        *body[:-1],
        "}",
        "",
    ]
    return "\n".join(lines)


def render(domains: list[model.Domain]) -> dict[str, str]:
    return {OUT: render_file(domains), DATA_OUT: data_file(domains)}
