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

from dataclasses import dataclass

from tools.codegen import model, names
from tools.codegen.langs._dart_layout import WIDTH, fit, literal
from tools.codegen.langs._dart_tables import table_lines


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
    if o.type == "uf":
        return [f"final {name} = o.read<String?>('{o.name}', null, 'C-NORM-9');"]
    return [f"final {name} = o.read<String?>('{o.name}', null);"]


def options_class() -> list[str]:
    """Return the class the adapters read options from. A null means that it is absent (C-OPT-2)."""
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
        "  /// The option [key], or [fallback] when it is left out or null. A value of",
        "  /// another type is `invalid_argument` with [rule].",
        "  T read<T>(String key, T fallback, [String rule = 'C-OPT-2']) {",
        "    final value = values[key] ?? fallback;",
        "    if (value is T) return value;",
        "    throw badArgument(fn, key, rule, 'option $key has the wrong type');",
        "  }",
        "}",
        "",
    ]


def argument_lines(fn: str, p: model.Param, i: int) -> list[str]:
    """Return the statement that reads argument i into `arg<i>`: its own name could hide an import, as `date` does."""
    record = model.record_name(p["type"])
    if record is not None:
        return [f"final arg{i} = _{names.camel(record)}(a[{i}], '{fn}');"]
    if p["type"] == "int":
        return [f"final arg{i} = readInt(a[{i}]);"]
    return [f"final arg{i} = {'readUf' if p['name'] == 'uf' else 'readText'}(a, {i});"]


def int_helper() -> list[str]:
    """Return the reader of an int argument, which a JSON number may write as 2.0 or 1e20 (DEC-336)."""
    return [
        "/// A JSON number as an int. A whole number written `2.0` or `1e20` is one",
        "/// too, held at the ends of the int range. Any other value is -1, which no",
        "/// function takes, so the library's own rule answers (DEC-336).",
        "int readInt(Object? value) => switch (value) {",
        "  final int whole => whole,",
        "  final double real when real == real.truncateToDouble() => real.toInt(),",
        "  _ => -1,",
        "};",
        "",
    ]


def text_helper() -> list[str]:
    """Return the reader of a text argument, and the exception of one that is not text."""
    return [
        "/// Argument [index] is not text, which a Dart `String` cannot hold (C-NORM-1).",
        "final class NotText implements Exception {",
        "  /// Creates the refusal of argument [index].",
        "  const new(this.index);",
        "",
        "  /// The position of the argument.",
        "  final int index;",
        "",
        "  @override",
        "  String toString() => 'not representable: argument $index is a String in Dart';",
        "}",
        "",
        "/// Argument [i] as text, or [NotText].",
        "String readText(List<Object?> a, int i) {",
        "  final value = a[i];",
        "  return value is String ? value : throw NotText(i);",
        "}",
        "",
    ]


def uf_helper() -> list[str]:
    """Return the reader of a UF argument, which is a choice from a list: one that is not text is a wrong choice."""
    return [
        "/// Argument [i], a UF. One that is not text is the empty text, so the library",
        "/// refuses it by its own rule (DEC-333).",
        "String readUf(List<Object?> a, int i) {",
        "  final value = a[i];",
        "  return value is String ? value : '';",
        "}",
        "",
    ]


def record_helpers() -> list[str]:
    """Return the readers of a record argument and its fields. The one record argument is PixCodeInput (pixCode.R34)."""
    return [
        "/// A record argument of [fn]. One that is not an object is `pixCode.R34`.",
        "Map<String, Object?> readRecord(Object? value, String fn) =>",
        "    value is Map<String, Object?>",
        "    ? value",
        "    : throw badArgument(fn, 'fields', 'pixCode.R34', 'not an object');",
        "",
        "/// Required field [key] of a record argument: its text, or null when it is",
        "/// missing or not text. The library refuses null in its own order.",
        "String? readRequired(Map<String, Object?> r, String key) {",
        "  final value = r[key];",
        "  return value is String ? value : null;",
        "}",
        "",
        "/// Optional field [key] of a record argument of [fn]. One that is not a [T] is",
        "/// `pixCode.R34`.",
        "T readField<T>(Map<String, Object?> r, String key, String fn) {",
        "  final value = r[key];",
        "  if (value is T) return value;",
        "  throw badArgument(fn, key, 'pixCode.R34', 'bad $key');",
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
    lines = [*read_opts, *read_args]  # C-SIG-12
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


def names_area(doc: str, name: str, lists: dict[str, list[str]]) -> list[str]:
    """Return a table of a list of names for each function of one domain, sorted by function id."""
    head = f"const Map<String, List<String>> {name} = {{"
    # dart format keeps one entry on the line of its map, unless its list of names is not empty
    if [*lists.values()] == [[]]:
        one = f"{head}'{next(iter(lists))}': []}};"
        if len(one) <= WIDTH:
            return [doc, one, ""]
    rows = [line for fn in sorted(lists) for line in fit(f"  '{fn}': [", [literal(n) for n in lists[fn]], "],")]
    return [doc, head, *rows, "};", ""]


def declared_area(d: model.Domain) -> list[str]:
    """Return the table of the option names each function of one domain declares (C-OPT-1)."""
    lists = {f.id: sorted(o.name for o in f.options) for f in d.functions}
    return names_area("/// The option names each function declares (C-OPT-1).", f"{area_var(d)}Declared", lists)


def params_area(d: model.Domain) -> list[str]:
    """Return the table of the arguments of each function of one domain, in order."""
    lists = {f.id: [x["name"] for x in f.params] for f in d.functions}
    return names_area("/// The arguments of each function, in order.", f"{area_var(d)}Params", lists)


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
        f"{names.camel(k)}: readRequired(r, '{k}')"
        if model.inner(t, "optional") is None
        else f"{names.camel(k)}: readField(r, '{k}', fn)"
        for k, t in d.types[record].items()
    ]
    typ = f"{alias(d)}.{record}"
    head = f"{typ} _{names.camel(record)}(Object? value, String fn) {{"
    return [head, "  final r = readRecord(value, fn);", *const, *check, *fit(f"  return {typ}(", fields, ");"), "}", ""]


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
    params = [x for d in domains for f in d.functions for x in f.params]
    types = {x["type"] for x in params}
    # one reader of each sort for every area, so its paths are one piece of code to cover
    helpers = [
        *(text_helper() if any(SCALARS.get(t) == "String" for t in types) else []),
        *(uf_helper() if any(x["name"] == "uf" for x in params) else []),
        *(int_helper() if "int" in types else []),
        *(record_helpers() if any(model.record_name(t) for t in types) else []),
    ]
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
            "/// The arguments of each function, in order.",
            *fit("const Map<String, List<String>> params = {", [f"...{area_var(d)}Params" for d in domains], "};"),
            "",
            *helpers,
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
            *params_area(d),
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
        flat = f"    {head}{', '.join(both)});"
        if len(first) <= WIDTH:
            typedef = [first, *body, closing]
        elif len(flat) <= WIDTH:  # dart format breaks after `=` and keeps the signature on one line
            typedef = [f"typedef Pin{stem} =", flat]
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
