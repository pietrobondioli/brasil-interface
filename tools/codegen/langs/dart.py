"""Dart backend: eval dispatch, signature pins and data tables for packages/dart (conventions C-NAME-1, C-SIG).

Writes, for both pub packages: lib/src/generated/registry.dart, the index of the eval dispatch (the Entry type, the
Options class, and the `registry` and `declared` maps joined from one area per domain); and per domain
lib/src/generated/registry/<domain>.dart (its entries, declared options and JSON helpers) and
bin/generated/pins/<domain>.dart (a typedef per public function, checked by the analyzer; `dart analyze` reads every
file of the package, so the pins need no index). Also lib/src/generated/<domain>_data.dart for each contract with
data tables. One file per domain keeps two pull requests that add different domains out of each other's files.
Hand-written code (domain libraries, src/, bin/eval.dart) is not generated. The output is already in dart format's
layout.
"""

import textwrap
from dataclasses import dataclass

from tools.codegen import model, names


@dataclass(frozen=True)
class Package:
    """A pub package: its folder and its name. Clients are async (C-NET-1)."""

    path: str
    name: str
    is_async: bool
    error: str


PACKAGES = {
    "core": Package("packages/dart", "brasil_interface", is_async=False, error="BrasilInterfaceException"),
    "apis": Package("packages/dart/apis", "brasil_interface_apis", is_async=True, error="BrasilInterfaceApiException"),
}
WIDTH = 80  # dart format's default page width
ENTRY_INDENT = 4  # a registry entry's body sits in a block, four spaces in
SCALARS = {"string": "String", "bool": "bool", "decimal": "String", "date": "String", "uf": "String", "int": "int"}


def alias(d: model.Domain) -> str:
    """Return the import prefix (lower_case_with_underscores, the library_prefixes lint): `voter_id`."""
    return names.snake(d.id)


def dart_type(d: model.Domain, t: str) -> str:
    """Return the Dart type of a contract type."""
    if t in SCALARS:
        return SCALARS[t]
    item = model.inner(t, "list")
    if item is not None:
        return f"List<{dart_type(d, item)}>"
    item = model.inner(t, "optional")
    if item is not None:
        return f"{dart_type(d, item)}?"
    name = model.record_name(t)
    if name is None:
        msg = f"dart backend: no Dart type for {t} in {d.id}"
        raise SystemExit(msg)
    return f"{alias(d)}.{name}"


def option_type(d: model.Domain, o: model.Option) -> str:
    """Return the type of an option. An enum is named after it (C-NAME-4), and a time is a Duration (C-NET-2)."""
    if o.enum_values:
        return f"{alias(d)}.{names.pascal(o.name)}"
    return {"bool": "bool", "int": "Duration"}.get(o.type, "String?")


def fit(head: str, items: list[str], tail: str, width: int = WIDTH) -> list[str]:
    """Return `head items tail` on one line, or one item per line with trailing commas when it is too wide."""
    one = f"{head}{', '.join(items)}{tail}"
    if len(one) <= width:
        return [one]
    indent = " " * (len(head) - len(head.lstrip()))
    return [head, *(f"{indent}  {x}," for x in items), f"{indent}{tail}"]


def option_rule(d: model.Domain, f: model.Function, o: model.Option) -> str:
    """Return the rule id that governs an option, such as `cep.R23`. Raise if its contract gives none."""
    for x in d.contract["functions"][f.op].get("options", []):
        if x["name"] == o.name and "rule" in x:
            return x["rule"]
    msg = f"{f.id}: option {o.name} has no rule in its contract"
    raise ValueError(msg)


def option_lines(d: model.Domain, f: model.Function, o: model.Option) -> list[str]:
    """Return the statements that read one option, or its default when absent, into a variable.

    An enum value that is not one of its choices is invalid_argument, raised before the call (C-OPT-2).
    """
    name = names.camel(o.name)
    if o.enum_values:
        typ = option_type(d, o)
        return [
            f"final {name}Name = o.read('{o.name}', '{o.default}');",
            *fit(f"if (!{typ}.values.any(", [f"(v) => v.name == {name}Name"], ")) {", WIDTH - ENTRY_INDENT),
            "  throw badArgument(",
            f"    '{f.id}',",
            f"    '{o.name}',",
            f"    '{option_rule(d, f, o)}',",
            f"    '{o.name} is not {' or '.join(o.enum_values)}',",
            "  );",
            "}",
            *fit(f"final {name} = {typ}.values.byName(", [f"{name}Name"], ");", WIDTH - ENTRY_INDENT),
        ]
    if o.type == "bool":
        return [f"final {name} = o.read('{o.name}', {str(o.default).lower()});"]
    if o.type == "int":
        return [f"final {name} = Duration(seconds: o.read('{o.name}', {o.default}));"]
    return [f"final {name} = o.read<String?>('{o.name}', null);"]


def options_class() -> list[str]:
    """Return the class the adapters read options from. A null passes only where the type is nullable (C-OPT-2)."""
    return [
        "/// The options of one request, for the function [fn].",
        "final class Options {",
        "  /// Creates the options of a request.",
        "  const new(this.fn, this.values);",
        "",
        "  /// The function id.",
        "  final String fn;",
        "",
        "  /// The JSON object of the request.",
        "  final Map<String, Object?> values;",
        "",
        "  /// The option [key], or [fallback] when the request leaves it out. A value",
        "  /// of another type is `invalid_argument`.",
        "  T read<T>(String key, T fallback) {",
        "    final value = values.containsKey(key) ? values[key] : fallback;",
        "    if (value is T) return value;",
        "    throw badArgument(fn, key, 'C-OPT-2', 'option $key has the wrong type');",
        "  }",
        "}",
        "",
    ]


def argument_lines(fn: str, p: model.Param, i: int) -> list[str]:
    """Return the statement that reads argument i into `arg<i>`: its own name could hide an import, as `date` does."""
    record = model.record_name(p["type"])
    if record is not None:
        return [f"final arg{i} = _{names.camel(record)}(a[{i}]! as Map<String, Object?>, '{fn}');"]
    if SCALARS[p["type"]] == "String":
        return fit(f"final arg{i} = readText(", ["a", str(i), f"'{fn}'", f"'{p['name']}'"], ");", WIDTH - ENTRY_INDENT)
    return [f"final arg{i} = a[{i}]! as {SCALARS[p['type']]};"]


def text_helper(p: Package) -> list[str]:
    """Return the reader of a text argument: a missing one, or one that is not a string, is invalid_input (C-NORM-1)."""
    return [
        "/// Argument [i] of [fn] as text. A missing argument, or one that is not a",
        "/// string, is `invalid_input` before the call (C-NORM-1). A predicate checks",
        "/// its value's type first and answers `false` (C-SIG-1).",
        "String readText(List<Object?> a, int i, String fn, String field) {",
        "  final value = i < a.length ? a[i] : null;",
        "  if (value is String) return value;",
        f"  throw {p.error}(",
        "    ErrorKind.invalidInput,",
        "    fn,",
        "    '$fn: $field is not text',",
        "    rule: 'C-NORM-1',",
        "    field: field,",
        "  );",
        "}",
        "",
    ]


def to_json(t: str, expr: str) -> str:
    """Return the expression that turns a result or a field into JSON."""
    item = model.inner(t, "list")
    name = model.record_name(item) if item is not None else None
    if name is not None:
        return f"[for (final r in {expr}) _json{name}(r)]"
    item = model.inner(t, "optional")
    name = model.record_name(item) if item is not None else None
    if name is not None:
        return f"{expr} == null ? null : _json{name}({expr})"
    name = model.record_name(t)
    return expr if name is None else f"_json{name}({expr})"


def registry_entry(p: Package, d: model.Domain, f: model.Function) -> list[str]:
    """Return one map entry: a statement per argument and option, then the call."""
    read_args = [line for i, x in enumerate(f.params) for line in argument_lines(f.id, x, i)]
    read_opts = [line for o in f.options for line in option_lines(d, f, o)]
    if f.kind == "predicate" and f.params and SCALARS.get(f.params[0]["type"]) == "String":
        # C-SIG-1: a predicate answers false for a value that is not a string, after its option checks (C-SIG-12)
        lines = [*read_opts, "if (a.isNotEmpty && a[0] is! String) return false;", *read_args]
    else:
        lines = [*read_args, *read_opts]
    args = [f"arg{i}" for i in range(len(f.params))] + [
        f"{names.camel(o.name)}: {names.camel(o.name)}" for o in f.options
    ]
    head = f"{'await ' if p.is_async else ''}{alias(d)}.{names.camel(f.op)}("
    value = to_json(f.returns, "result")
    width = WIDTH - ENTRY_INDENT
    if value == "result":
        lines += fit(f"return {head}", args, ");", width)
    else:
        lines += fit(f"final result = {head}", args, ");", width)
        lines.append(f"return {value};")
    key = f"  '{f.id}': (a, o)"
    if len(lines) == 1:
        return [f"{key} => {lines[0].removeprefix('return ')[:-1]},"]
    return [f"{key} {'async ' if p.is_async else ''}{{", *(f"    {line}" for line in lines), "  },"]


def area_var(d: model.Domain) -> str:
    """Return the prefix of the top-level names one domain area exports: `cidTen` for `cid10` is `cid10`."""
    return names.camel(d.id)


def declared_area(d: model.Domain) -> list[str]:
    """Return the table of the option names each function of one domain declares (C-OPT-1), sorted by function id."""
    head = f"const Map<String, List<String>> {area_var(d)}Declared = {{"
    # dart format keeps one entry on the line of its map, unless its list of names is not empty
    if len(d.functions) == 1 and not d.functions[0].options:
        f = d.functions[0]
        one = f"{head}'{f.id}': [{', '.join(literal(n) for n in sorted(o.name for o in f.options))}]}};"
        if len(one) <= WIDTH:
            return ["/// The option names each function declares (C-OPT-1).", one, ""]
    rows = [
        line
        for f in sorted(d.functions, key=lambda f: f.id)
        for line in fit(f"  '{f.id}': [", [literal(n) for n in sorted(o.name for o in f.options)], "],")
    ]
    return [
        "/// The option names each function declares (C-OPT-1).",
        head,
        *rows,
        "};",
        "",
    ]


def json_helper(d: model.Domain, record: str) -> list[str]:
    """Return the record -> JSON map helper, with the spec's field names (C-NAME-5).

    As dart format lays it out: a head that fits with the `{` stays on one line. Otherwise the map moves
    to the line after `=>` when the head up to `=>` fits, one item per line when the map is still too wide.
    Otherwise the parameter takes a line of its own.
    """
    items = [f"'{k}': {to_json(t, f'r.{names.camel(k)}')}" for k, t in d.types[record].items()]
    arrow = f"Map<String, Object?> _json{record}({alias(d)}.{record} r) =>"
    if len(f"{arrow} {{") <= WIDTH:
        return fit(f"{arrow} {{", items, "};")
    body = f"    {{{', '.join(items)}}};"
    if len(arrow) <= WIDTH and len(body) <= WIDTH:
        return [arrow, body]
    if len(arrow) <= WIDTH:
        return [arrow, "    {", *(f"      {x}," for x in items), "    };"]
    return [
        f"Map<String, Object?> _json{record}(",
        f"  {alias(d)}.{record} r,",
        *fit(") => {", items, "};"),
    ]


def record_helper(d: model.Domain, record: str) -> list[str]:
    """Return the JSON map -> record helper of a record argument. An undeclared field is invalid_argument (C-OPT-1)."""
    const = fit("  const keys = [", [literal(k) for k in sorted(d.types[record])], "];")
    check = [
        "  for (final key in r.keys) {",
        "    if (!keys.contains(key)) {",
        "      throw badArgument(fn, key, 'C-OPT-1', 'unknown field $key');",
        "    }",
        "  }",
    ]
    fields = [
        f"{names.camel(k)}: r['{k}']{'!' if model.inner(t, 'optional') is None else ''} as {dart_type(d, t)}"
        for k, t in d.types[record].items()
    ]
    typ = f"{alias(d)}.{record}"
    head = f"{typ} _{names.camel(record)}(Map<String, Object?> r, String fn) {{"
    return [head, *const, *check, *fit(f"  return {typ}(", fields, ");"), "}", ""]


def imports(p: Package, domains: list[model.Domain]) -> list[str]:
    """Return the import of each domain library, with its prefix."""
    return sorted(f"import 'package:{p.name}/{names.snake(d.id)}.dart' as {alias(d)};" for d in domains)


def registry(p: Package, domains: list[model.Domain]) -> str:
    """Return registry.dart, the index: the eval dispatch joined from one area per domain, and the options class."""
    head = sorted(
        [
            *(f"import 'package:{p.name}/src/generated/registry/{names.snake(d.id)}.dart';" for d in domains),
            f"import 'package:{p.name}/src/errors.dart';",
        ]
    )
    result = "Future<Object?>" if p.is_async else "Object?"
    typedef = fit(f"typedef Entry = {result} Function(", ["List<Object?> a", "Options o"], ");")
    # one text reader for every area, so its error path is one piece of code to cover
    texts = any(SCALARS.get(x["type"]) == "String" for d in domains for f in d.functions for x in f.params)
    return "\n".join(
        [
            f"// {model.HEADER}",
            *head,
            "",
            "/// One eval call: the JSON arguments and options in, the result out.",
            *typedef,
            "",
            *options_class(),
            "/// The option names each function declares (C-OPT-1). The JSON boundary",
            "/// rejects any other key.",
            *fit("const Map<String, List<String>> declared = {", [f"...{area_var(d)}Declared" for d in domains], "};"),
            "",
            *(text_helper(p) if texts else []),
            "/// Every public function by id, as the eval program dispatches it.",
            *fit("final Map<String, Entry> registry = {", [f"...{area_var(d)}Entries" for d in domains], "};"),
            "",
        ]
    )


def registry_area(p: Package, d: model.Domain) -> str:
    """Return registry/<domain>.dart: the declared options, the JSON helpers and the entries of one domain."""
    results = model.records_in(d, [f.returns for f in d.functions])
    args = model.records_in(d, [x["type"] for f in d.functions for x in f.params])
    helpers: list[str] = []
    for record in results:
        helpers += [*json_helper(d, record), ""]
    for record in args:
        helpers += record_helper(d, record)
    head = [f"import 'package:{p.name}/{names.snake(d.id)}.dart' as {alias(d)};"]
    head += [f"import 'package:{p.name}/src/generated/registry.dart';"]
    # record readers and enum option checks throw; an import nothing uses is a lint error
    if args or any(o.enum_values for f in d.functions for o in f.options):
        head += [f"import 'package:{p.name}/src/errors.dart';"]
    return "\n".join(
        [
            f"// {model.HEADER}",
            *sorted(head),
            "",
            *declared_area(d),
            *helpers,
            f"/// The entries of {d.id}, by function id.",
            f"final Map<String, Entry> {area_var(d)}Entries = {{",
            *(line for f in d.functions for line in registry_entry(p, d, f)),
            "};",
            "",
        ]
    )


def pin(p: Package, d: model.Domain, f: model.Function) -> list[str]:
    """Return the typedef of one public function and a const that the analyzer checks against it."""
    stem = names.pascal(d.id) + names.pascal(f.op)
    params = [f"{dart_type(d, x['type'])} {names.camel(x['name'])}" for x in f.params]
    options = [f"{option_type(d, o)} {names.camel(o.name)}" for o in f.options]
    returns = dart_type(d, f.returns)
    head = f"{f'Future<{returns}>' if p.is_async else returns} Function("
    both = [*params, *(["{" + ", ".join(options) + "}"] if options else [])]
    one = f"typedef Pin{stem} = {head}{', '.join(both)});"
    after_equals = f"    {head}{', '.join(both)});"
    if len(one) <= WIDTH:
        typedef = [one]
    elif not options and len(f"typedef Pin{stem} = {head}") > WIDTH and len(after_equals) <= WIDTH:
        typedef = [f"typedef Pin{stem} =", after_equals]  # dart format breaks after "=" when even the head is too wide
    else:
        opened = [*params[:-1], f"{params[-1]}, {{"] if params and options else params
        body = [f"  {x}{'' if x.endswith('{') else ','}" for x in [*opened, *options]]
        opening = "{" if options and not params else ""
        closing = "});" if options else ");"
        first = f"typedef Pin{stem} = {head}{opening}"
        if len(first) <= WIDTH:
            typedef = [first, *body, closing]
        else:  # dart format breaks after `=` and indents the signature by four
            typedef = [f"typedef Pin{stem} =", f"    {head}{opening}", *(f"    {x}" for x in body), f"    {closing}"]
    target = f"{alias(d)}.{names.camel(f.op)}"
    decl = f"const Pin{stem} pin{stem} ="
    const = f"{decl} {target};"
    if len(const) <= WIDTH:
        return [*typedef, const]
    if len(decl) <= WIDTH:  # dart format's own break: after "=", indented four
        return [*typedef, decl, f"    {target};"]
    return [*typedef, f"const Pin{stem}", f"pin{stem} = {target};"]


def pins_area(p: Package, d: model.Domain) -> str:
    """Return bin/generated/pins/<domain>.dart: one typed const per public function of one domain."""
    body = [line for f in d.functions for line in pin(p, d, f)]
    return "\n".join([f"// {model.HEADER}", *imports(p, [d]), "", *body, ""])


def literal(v: str | list[str] | None) -> str:
    """Return a table value as a Dart const: a string, a list of strings, or null."""
    if isinstance(v, list):
        return "[" + ", ".join(literal(x) for x in v) + "]"
    if v is None:
        return "null"
    text = str(v)
    quote = '"' if "'" in text else "'"
    return f"{'r' if '$' in text else ''}{quote}{text}{quote}"  # a raw string keeps a bare $ literal


def parts_of(text: str, size: int) -> list[str]:
    """Return a text as Dart literals of at most `size` characters, cut after spaces so the lint keeps a space."""
    parts: list[str] = []
    rest = text
    while len(rest) > size:
        cut = rest.rfind(" ", 0, size) + 1
        if cut == 0:
            msg = f"dart table text has no space to split at: {text!r}"
            raise ValueError(msg)
        parts.append(rest[:cut])
        rest = rest[cut:]
    return [literal(p) for p in [*parts, rest]]


def adjacent(text: str | None, indent: int) -> list[str]:
    """Return a text as Dart lines at `indent`, no comma: adjacent literals when too long, four more each."""
    if text is None or len(literal(text)) + indent + 1 <= WIDTH:
        return [" " * indent + literal(text)]
    parts = parts_of(text, WIDTH - indent - 7)
    return [" " * indent + parts[0], *(" " * (indent + 4) + p for p in parts[1:])]


def long_texts(var: str, table: model.RowTable) -> dict[str, str]:
    """Name each list item too long for its line. Adjacent literals are no list item (lint): the list names a const."""
    long = [x for r in table.rows for c in r if isinstance(c, list) for x in c if len(literal(x)) + 7 > WIDTH]
    return {x: f"_{var}Text{i}" for i, x in enumerate(dict.fromkeys(long), 1)}


def text_decl(name: str, text: str) -> list[str]:
    """Return the top-level const of a long list item: adjacent literals, each line within WIDTH."""
    parts = parts_of(text, WIDTH - 7)
    return [f"const {name} =", *(f"    {p}" for p in parts[:-1]), f"    {parts[-1]};", ""]


def cell_text(cell: str | list[str] | None, names: dict[str, str]) -> str:
    """Return a cell as one Dart literal; a list item too long for its line is written as its const's name."""
    if isinstance(cell, list):
        return "[" + ", ".join(names.get(x, literal(x)) for x in cell) + "]"
    return literal(cell)


def cell_lines(cell: str | list[str] | None, names: dict[str, str]) -> list[str]:
    """Return one cell at the cell indent, no comma. A list too long for a line gets one item per line."""
    if not isinstance(cell, list):
        return adjacent(cell, 4)
    if len(cell_text(cell, names)) + 5 <= WIDTH:
        return ["    " + cell_text(cell, names)]
    return ["    [", *(f"      {names.get(x, literal(x))}," for x in cell), "    ]"]


def row_lines(row: list[str | list[str] | None], names: dict[str, str]) -> list[str]:
    """Return one row of a record table; a row that does not fit a line gets one cell per line."""
    if len(row) == 1:  # a one-column row is a bare value: Dart has no one-field record type
        return [f"  {cell_text(row[0], names)},"]
    flat = fit("  (", [cell_text(c, names) for c in row], "),")
    if all(len(line) <= WIDTH for line in flat):
        return flat
    lines = ["  ("]
    for c in row:
        lines += cell_lines(c, names)
        lines[-1] += ","
    return [*lines, "  ),"]


def table_lines(d: model.Domain, name: str, table: model.KeyTable | model.RowTable) -> list[str]:
    """Return one table: a const map by key, or a const list of Dart records. An absent cell is null."""
    var = names.camel(d.id) + names.pascal(name)
    doc = f"/// {d.id} data `{name}` (rule {table.rule})."
    if isinstance(table, model.KeyTable):
        lists = any(isinstance(v, list) for v in table.values.values())
        head = f"const Map<String, {'List<String>' if lists else 'String'}> {var} = {{"
        rows = [f"  {literal(k)}: {literal(v)}," for k, v in table.values.items()]
        return [doc, head, *rows, "};", ""]
    cells = [
        ("List<String>" if model.is_list_column(table, i) else "String")
        + ("?" if any(r[i] is None for r in table.rows) else "")
        for i in range(len(table.columns))
    ]
    long_names = long_texts(var, table)
    typ = f"List<{cells[0]}>" if len(cells) == 1 else f"List<({', '.join(cells)})>"
    rows = [line for r in table.rows for line in row_lines(r, long_names)]
    head = f"const {typ} {var} = ["
    if len(head) > WIDTH:  # dart format keeps the name on its own line
        head = f"const {typ}\n{var} = ["
    columns = textwrap.wrap(f"/// Columns: {', '.join(table.columns)}.", WIDTH, subsequent_indent="/// ")
    return [
        *(line for text, name in long_names.items() for line in text_decl(name, text)),
        doc,
        *columns,
        *head.split("\n"),
        *rows,
        "];",
        "",
    ]


def render(domains: list[model.Domain]) -> dict[str, str]:
    """Return every Dart file the backend writes, by path. A data file is loaded by its own domain only."""
    out: dict[str, str] = {}
    for package, p in PACKAGES.items():
        own = [d for d in domains if d.package == package]
        areas = [d for d in own if d.functions]
        out[f"{p.path}/lib/src/generated/registry.dart"] = registry(p, areas)
        for d in areas:
            out[f"{p.path}/lib/src/generated/registry/{names.snake(d.id)}.dart"] = registry_area(p, d)
            out[f"{p.path}/bin/generated/pins/{names.snake(d.id)}.dart"] = pins_area(p, d)
        for d in own:
            if d.tables:
                tables = [line for name, table in d.tables.items() for line in table_lines(d, name, table)]
                text = "\n".join([f"// {model.HEADER}", "", *tables])
                out[f"{p.path}/lib/src/generated/{names.snake(d.id)}_data.dart"] = text
    return out
