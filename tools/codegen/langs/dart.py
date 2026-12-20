"""Dart backend: eval dispatch, signature pins and data tables for packages/dart (conventions C-NAME-1, C-SIG).

Writes packages/dart/bin/generated/registry.dart (function id -> native call with JSON adapters),
packages/dart/bin/generated/pins.dart (a typedef per public function, checked by the analyzer) and
packages/dart/lib/src/generated/<domain>_data.dart (each `data` table of a contract, as a const map).
Hand-written code (domain libraries, src/, bin/eval.dart) is not generated.
"""

import json

from tools.codegen import model, names

PKG = "brasil_interface"
BIN = "packages/dart/bin/generated"
LIB = "packages/dart/lib/src/generated"


def alias(d: model.Domain) -> str:
    """The import prefix (lower_case_with_underscores, the library_prefixes lint): `voter_id`."""
    return names.snake(d.id)


SCALARS = {"string": "String", "bool": "bool"}


def dart_type(t: str, d: model.Domain) -> str:
    if t in SCALARS:
        return SCALARS[t]
    if t.startswith("record<"):
        return f"{alias(d)}.{t[7:-1]}"
    raise SystemExit(f"dart backend: no Dart type for {t} in {d.id}")


def option_type(d: model.Domain, opt: model.Option) -> str:
    """Option named params: bool, or the enum type named after the option (C-NAME-4)."""
    if opt.type == "bool":
        return "bool"
    if opt.enum_values:
        return f"{alias(d)}.{names.pascal(opt.name)}"
    raise SystemExit(f"dart backend: no option type for {opt.type}")


def option_arg(d: model.Domain, opt: model.Option) -> str:
    """The JSON value of one option, or its default when absent (C-NULL-1, options default)."""
    if opt.type == "bool":
        return f"(o['{opt.name}'] ?? {json.dumps(opt.default)}) as bool"
    enum_type = option_type(d, opt)
    return f"{enum_type}.values.byName((o['{opt.name}'] ?? '{opt.default}') as String)"


WIDTH = 80  # dart format's default page width


def arguments(d: model.Domain, f: model.Function) -> list[str]:
    args = [f"a[{i}] as String" for i in range(len(f.params))]
    args += [f"{names.camel(o.name)}: {option_arg(d, o)}" for o in f.options]
    return args


def fit(lines: list[str]) -> list[str]:
    """Fail when a line is wider than dart format allows: the layout below must never need a reflow."""
    for line in lines:
        if len(line) > WIDTH:
            raise SystemExit(f"dart backend: line over {WIDTH} columns: {line}")
    return lines


def record_helper(d: model.Domain, t: str) -> list[str]:
    """Record -> JSON map with the spec's field names (C-NAME-5), in dart format's layout."""
    fields = d.types[t]
    head = f"Map<String, Object?> _json{t}({alias(d)}.{t} r) => {{"
    pairs = [f"'{f}': r.{names.camel(f)}" for f in fields]
    one = f"{head}{', '.join(pairs)}}};"
    if len(one) <= WIDTH:
        return [one]
    return fit([head, *[f"  {p}," for p in pairs], "};"])


def call_of(d: model.Domain, f: model.Function) -> tuple[str, list[str]]:
    """The call as (head, args), for the record wrapper or the plain call."""
    return f"{alias(d)}.{names.camel(f.op)}(", arguments(d, f)


def registry_entry(d: model.Domain, f: model.Function) -> list[str]:
    """One map entry, laid out the way dart format lays it out: one line, else the body after `=>`,
    else one argument per line."""
    key = f"  '{f.id}': (a, o) =>"
    head, args = call_of(d, f)
    if f.returns.startswith("record<"):
        head = f"_json{f.returns[7:-1]}({head}"
        close = "))"
    else:
        dart_type(f.returns, d)  # checks the type is known
        close = ")"
    body = f"{head}{', '.join(args)}{close}"
    if len(f"{key} {body},") <= WIDTH:
        return [f"{key} {body},"]
    if len(f"      {body},") <= WIDTH:
        return fit([key, f"      {body},"])
    if f.returns.startswith("record<"):
        raise SystemExit(f"dart backend: record call too long to lay out: {f.id}")
    return fit([f"{key} {head}", *[f"    {a}," for a in args], "  ),"])


def registry(domains: list[model.Domain]) -> str:
    imports = sorted(f"import 'package:{PKG}/{names.snake(d.id)}.dart' as {alias(d)};" for d in domains)
    records = [(d, f.returns[7:-1]) for d in domains for f in d.functions if f.returns.startswith("record<")]
    helpers = [line for d, t in records for line in record_helper(d, t)]
    entries = [line for d in domains for f in d.functions for line in registry_entry(d, f)]
    return "\n".join(
        [
            f"// {model.HEADER}",
            *imports,
            "",
            "typedef Entry = Object? Function(List<Object?> a, Map<String, Object?> o);",
            "",
            *helpers,
            "",
            "final Map<String, Entry> registry = {",
            *entries,
            "};",
            "",
        ]
    )


def pin(d: model.Domain, f: model.Function) -> list[str]:
    stem = names.pascal(d.id) + names.pascal(f.op)
    params = [f"String {names.camel(p['name'])}" for p in f.params]
    if f.options:
        params.append("{" + ", ".join(f"{option_type(d, o)} {names.camel(o.name)}" for o in f.options) + "}")
    sig = f"{dart_type(f.returns, d)} Function({', '.join(params)})"
    return [f"typedef Pin{stem} = {sig};", f"final Pin{stem} pin{stem} = {alias(d)}.{names.camel(f.op)};"]


def pins(domains: list[model.Domain]) -> str:
    imports = sorted(f"import 'package:{PKG}/{names.snake(d.id)}.dart' as {alias(d)};" for d in domains)
    body = [line for d in domains for f in d.functions for line in pin(d, f)]
    return "\n".join([f"// {model.HEADER}", *imports, "", *body, ""])


def data_literal(v: object) -> str:
    """A table value as a Dart const: a string, or a list of strings."""
    if isinstance(v, str):
        return f"'{v}'"
    if isinstance(v, list) and all(isinstance(x, str) for x in v):
        return "[" + ", ".join(data_literal(x) for x in v) + "]"
    raise SystemExit(f"dart backend: no Dart literal for data value {v!r}")


def data_type(values: dict) -> str:
    """The map's value type, from the values of one table (all strings or all lists)."""
    if all(isinstance(v, str) for v in values.values()):
        return "String"
    if all(isinstance(v, list) for v in values.values()):
        return "List<String>"
    raise SystemExit("dart backend: a data table mixes strings and lists")


def data_tables(d: model.Domain) -> str | None:
    """Each `data` table is a const map from its key to its value (generated, never retyped)."""
    tables = d.contract.get("data")
    if not tables:
        return None
    out = [f"// {model.HEADER}", ""]
    for name, table in tables.items():
        kind = data_type(table["values"])
        out.append(f"/// {d.id} data `{name}` (rule {table['rule']}), generated from the contract.")
        out.append(f"const Map<String, {kind}> {names.camel(d.id)}{names.pascal(name)} = {{")
        out += [f"  {data_literal(k)}: {data_literal(v)}," for k, v in table["values"].items()]
        out += ["};", ""]
    return "\n".join(out)


def render(domains: list[model.Domain]) -> dict[str, str]:
    out = {
        f"{BIN}/registry.dart": registry(domains),
        f"{BIN}/pins.dart": pins(domains),
    }
    for d in domains:
        text = data_tables(d)
        if text is not None:
            out[f"{LIB}/{names.snake(d.id)}_data.dart"] = text
    return out
