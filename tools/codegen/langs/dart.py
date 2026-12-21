"""Dart backend: eval dispatch, signature pins and data tables for packages/dart (conventions C-NAME-1, C-SIG).

Writes packages/dart/lib/src/generated/registry.dart (function id -> native call with JSON adapters),
packages/dart/bin/generated/pins.dart (a typedef per public function, checked by the analyzer) and
packages/dart/lib/src/generated/<domain>_data.dart (each `data` table of a contract, as a const map).
Hand-written code (domain libraries, src/, bin/eval.dart) is not generated.
"""

import json

from tools.codegen import model, names

PKG = "brasil_interface"
BIN = "packages/dart/bin/generated"
LIB = "packages/dart/lib/src/generated"
WIDTH = 80  # dart format's default page width

SCALARS = {"string": "String", "bool": "bool"}


def alias(d: model.Domain) -> str:
    """Return the import prefix (lower_case_with_underscores, the library_prefixes lint): `voter_id`."""
    return names.snake(d.id)


def dart_type(t: str, d: model.Domain) -> str:
    """Return the Dart type of a contract type: a scalar, or a record of the domain's library."""
    if t in SCALARS:
        return SCALARS[t]
    if t.startswith("record<"):
        return f"{alias(d)}.{t[7:-1]}"
    msg = f"dart backend: no Dart type for {t} in {d.id}"
    raise SystemExit(msg)


def option_type(d: model.Domain, opt: model.Option) -> str:
    """Return the type of an option: bool, or the enum type named after the option (C-NAME-4)."""
    if opt.type == "bool":
        return "bool"
    if opt.enum_values:
        return f"{alias(d)}.{names.pascal(opt.name)}"
    msg = f"dart backend: no option type for {opt.type}"
    raise SystemExit(msg)


def option_arg(d: model.Domain, opt: model.Option) -> str:
    """Return the JSON value of one option, or its default when absent (C-NULL-1, options default)."""
    if opt.type == "bool":
        return f"(o['{opt.name}'] ?? {json.dumps(opt.default)}) as bool"
    enum_type = option_type(d, opt)
    return f"{enum_type}.values.byName((o['{opt.name}'] ?? '{opt.default}') as String)"


def arguments(d: model.Domain, f: model.Function) -> list[str]:
    """Return the call arguments: the parameters as strings (checked nullable casts), then the options."""
    args = [f"a[{i}]! as String" for i in range(len(f.params))]
    args += [f"{names.camel(o.name)}: {option_arg(d, o)}" for o in f.options]
    return args


def fit(lines: list[str]) -> list[str]:
    """Return the lines, or fail when one is wider than dart format allows: the layout must never need a reflow."""
    for line in lines:
        if len(line) > WIDTH:
            msg = f"dart backend: line over {WIDTH} columns: {line}"
            raise SystemExit(msg)
    return lines


def record_helper(d: model.Domain, t: str) -> list[str]:
    """Return the record -> JSON map helper with the spec's field names (C-NAME-5), in dart format's layout."""
    fields = d.types[t]
    head = f"Map<String, Object?> _json{t}({alias(d)}.{t} r) => {{"
    pairs = [f"'{f}': r.{names.camel(f)}" for f in fields]
    one = f"{head}{', '.join(pairs)}}};"
    if len(one) <= WIDTH:
        return [one]
    return fit([head, *[f"  {p}," for p in pairs], "};"])


def call_of(d: model.Domain, f: model.Function) -> tuple[str, list[str]]:
    """Return the call as (head, args), for the record wrapper or the plain call."""
    return f"{alias(d)}.{names.camel(f.op)}(", arguments(d, f)


def registry_entry(d: model.Domain, f: model.Function) -> list[str]:
    """Return one map entry, laid out the way dart format lays it out.

    One line, else the body after `=>`, else one argument per line.
    """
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
        msg = f"dart backend: record call too long to lay out: {f.id}"
        raise SystemExit(msg)
    return fit([f"{key} {head}", *[f"    {a}," for a in args], "  ),"])


def registry(domains: list[model.Domain]) -> str:
    """Return registry.dart: the eval dispatch from function id to its call."""
    imports = sorted(f"import 'package:{PKG}/{names.snake(d.id)}.dart' as {alias(d)};" for d in domains)
    records = [(d, f.returns[7:-1]) for d in domains for f in d.functions if f.returns.startswith("record<")]
    helpers = [line for d, t in records for line in record_helper(d, t)]
    entries = [line for d in domains for f in d.functions for line in registry_entry(d, f)]
    return "\n".join(
        [
            f"// {model.HEADER}",
            *imports,
            "",
            "/// One eval call: the JSON arguments and options in, the result out.",
            "typedef Entry = Object? Function(List<Object?> a, Map<String, Object?> o);",
            "",
            *helpers,
            "",
            "/// Every public function by id, as the eval program dispatches it.",
            "final Map<String, Entry> registry = {",
            *entries,
            "};",
            "",
        ]
    )


def pin(d: model.Domain, f: model.Function) -> list[str]:
    """Return the typedef of one public function and a const that the analyzer checks against it."""
    stem = names.pascal(d.id) + names.pascal(f.op)
    params = [f"String {names.camel(p['name'])}" for p in f.params]
    if f.options:
        params.append("{" + ", ".join(f"{option_type(d, o)} {names.camel(o.name)}" for o in f.options) + "}")
    sig = f"{dart_type(f.returns, d)} Function({', '.join(params)})"
    return [f"typedef Pin{stem} = {sig};", f"const Pin{stem} pin{stem} = {alias(d)}.{names.camel(f.op)};"]


def pins(domains: list[model.Domain]) -> str:
    """Return pins.dart: one typed const per public function."""
    imports = sorted(f"import 'package:{PKG}/{names.snake(d.id)}.dart' as {alias(d)};" for d in domains)
    body = [line for d in domains for f in d.functions for line in pin(d, f)]
    return "\n".join([f"// {model.HEADER}", *imports, "", *body, ""])


def data_literal(v: str | list[str]) -> str:
    """Return a table value as a Dart const: a string, or a list of strings."""
    if isinstance(v, str):
        return f"'{v}'"
    return "[" + ", ".join(data_literal(x) for x in v) + "]"


def data_type(values: dict[str, str | list[str]]) -> str:
    """Return the map's value type from the values of one table (all strings or all lists)."""
    if all(isinstance(v, str) for v in values.values()):
        return "String"
    if all(isinstance(v, list) for v in values.values()):
        return "List<String>"
    msg = "dart backend: a data table mixes strings and lists"
    raise SystemExit(msg)


def data_tables(d: model.Domain) -> str | None:
    """Return the data file of a domain: each `data` table as a const map (generated, never retyped)."""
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
    """Return every Dart file the backend writes, by path."""
    out = {
        f"{LIB}/registry.dart": registry(domains),
        f"{BIN}/pins.dart": pins(domains),
    }
    for d in domains:
        text = data_tables(d)
        if text is not None:
            out[f"{LIB}/{names.snake(d.id)}_data.dart"] = text
    return out
