"""Ruby backend: eval registry and data tables for packages/ruby (conventions C-NAME-1, C-NAME-3, C-OPT-1).

Writes, for both gems, registry.rb (function id to [call taking JSON args and options, option
names]), and for the core gem tables.rb with the data blocks of the contracts, plus one file per
large table. The domain modules, the eval program, wire.rb (records from JSON) and the RBS signatures
are hand-written; Steep checks them against the generated files.
"""

import json

from tools.codegen import model, names

# The folder of each gem's files, and the module its registry sits in.
PACKAGES = {
    "core": ("packages/ruby/lib/brasil_interface", ["BrasilInterface"]),
    "apis": ("packages/ruby/apis/lib/brasil_interface/apis", ["BrasilInterface", "Apis"]),
}
MAGIC = "# frozen_string_literal: true"


def method(f: model.Function) -> str:
    """C-NAME-3: a predicate drops `is` and ends in `?`."""
    if f.kind == "predicate":
        return names.snake(names.strip_is(f.op)) + "?"
    return names.snake(f.op)


def kwargs(f: model.Function, *, symbols: bool) -> str:
    """Keyword options. With symbols, a wire enum string becomes a symbol (naming.json, apis gem only).

    The core gem keeps its string enums until naming.json is applied there.
    """
    enums = [names.snake(o.name) for o in f.options if o.enum_values] if symbols else []
    if not enums:
        return "**opts"
    syms = " ".join(enums)
    return "**opts.to_h { |k, v| [k, (v.is_a?(String) && %i[" + syms + "].include?(k)) ? v.to_sym : v] }"


def entry(d: model.Domain, f: model.Function) -> str:
    """One registry line. Dispatch is public_send: Steep cannot check a splat into a fixed-arity method."""
    mod = names.module("ruby", d.id)
    args = ["*args"] if f.params else []
    record = model.record_name(f.params[0]["type"]) if f.params else None
    if record is not None:
        args = [f'Wire.record("{f.id}", {mod}::{record}, args[0])']
    if f.options:
        args.append(kwargs(f, symbols=d.package == "apis"))
    lam = ", ".join(["args" if f.params else "_args", "opts" if f.options else "_opts"])
    call = f"{mod}.public_send({', '.join([f':{method(f)}', *args])})"
    opts = " ".join(o.name for o in f.options)
    return f'"{f.id}" => [->({lam}) {{ {call} }}, %w[{opts}]]'


def nested(modules: list[str], body: list[str]) -> str:
    """Return a file with the body inside the given modules."""
    lines = [MAGIC, "", f"# {model.HEADER}", ""]
    lines += [f"{'  ' * i}module {m}" for i, m in enumerate(modules)]
    lines += [f"{'  ' * len(modules)}{line}" if line else "" for line in body]
    lines += [f"{'  ' * i}end" for i in reversed(range(len(modules)))]
    return "\n".join([*lines, ""])


def registry(modules: list[str], domains: list[model.Domain]) -> str:
    """Return registry.rb: every function of every domain, in spec order."""
    entries = [f"  {entry(d, f)}," for d in domains for f in d.functions]
    entries[-1] = entries[-1][:-1]
    return nested(
        modules,
        [
            "# Eval dispatch: function id to [call, option names] (generated, see tools/codegen/langs/ruby.py).",
            "REGISTRY = {",
            *entries,
            "}",
            "REGISTRY.freeze",
        ],
    )


def literal(v: str | list[str] | None) -> str:
    """Return a table value as Ruby source."""
    if isinstance(v, list):
        return f"[{', '.join(json.dumps(x) for x in v)}]"
    return "nil" if v is None else json.dumps(v, ensure_ascii=False)


def key_table(const: str, table: model.KeyTable) -> list[str]:
    """Return a table read by key as a frozen hash.

    An empty list gets a type assertion: Steep cannot type a bare [] with no expected type.
    The comma goes before the comment.
    """
    items = list(table.values.items())
    rows: list[str] = []
    for i, (k, v) in enumerate(items):
        comma = "" if i == len(items) - 1 else ","
        rows.append(f"  {literal(k)} => {literal(v)}{comma}{' #: Array[String]' if v == [] else ''}")
    return [f"# {table.rule}", f"{const} = {{", *rows, "}", f"{const}.each_value(&:freeze).freeze"]


def row_table(const: str, table: model.RowTable) -> list[str]:
    """Return a table of rows as a frozen array of frozen arrays. An absent cell is nil."""
    rows = [f"  [{', '.join(literal(c) for c in r)}]," for r in table.rows]
    rows[-1] = rows[-1][:-1]
    columns = ", ".join(names.snake(c) for c in table.columns)
    return [f"# {table.rule}: {columns}", f"{const} = [", *rows, "]", f"{const}.each(&:freeze).freeze"]


def tables(modules: list[str], domains: list[model.Domain]) -> dict[str, str]:
    """Return tables.rb, and one file per large table, which only its own domain requires (C-VER-3)."""
    small = ["# Data blocks of the spec contracts (generated)."]
    out: dict[str, str] = {}
    for d in domains:
        for key, table in d.tables.items():
            const = f"{names.upper_snake(d.id)}_{names.upper_snake(key)}"
            if isinstance(table, model.KeyTable):
                small += key_table(const, table)
            elif table.large:
                out[f"{const.lower()}.rb"] = nested([*modules, "Tables"], row_table(const, table))
            else:
                small += row_table(const, table)
    return {"tables.rb": nested([*modules, "Tables"], small), **out}


def render(domains: list[model.Domain]) -> dict[str, str]:
    """Return the generated files of both gems, keyed by path."""
    out: dict[str, str] = {}
    for package, (path, modules) in PACKAGES.items():
        own = [d for d in domains if d.package == package]
        files = {"registry.rb": registry(modules, own)}
        if any(d.tables for d in own):
            files.update(tables(modules, own))
        out.update({f"{path}/{name}": text for name, text in files.items()})
    return out
