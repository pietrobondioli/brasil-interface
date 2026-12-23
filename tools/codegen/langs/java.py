"""Java backend: the conformance dispatch, the signature pins and the data tables of both Maven modules.

Writes, for core (packages/java) and apis (packages/java/apis):
- Generated.java, in the test sources: the index. It routes a function id by its domain prefix to
  Generated<Area>.java, one class per domain: function id -> native call with JSON adapters (PROTOCOL.md).
  The readers (Adapter.java) are hand-written.
- Pins<Area>.java, one per domain, has one field per public overload, typed by its spec signature. A
  method reference to the wrong overload or return type fails to compile. javac finds the area files
  itself, so the pins have no index. FunctionN.java holds an interface java.util.function lacks (N = 3..5).
- Data.java, in the library, and one <Table>Data.java per large table.

Java names come from naming.json. The output follows google-java-format (100 columns, 2-space indent,
continuation +4), so spotless passes: a call that could need a break is split into short statements.
"""

import json
from dataclasses import dataclass

from tools.codegen import model, names


@dataclass(frozen=True)
class Package:
    """The Java package of a Maven module, and its folder."""

    name: str
    root: str

    def path(self, sources: str) -> str:
        """Return the folder of the package under src/main or src/test."""
        return f"{self.root}/src/{sources}/java/{self.name.replace('.', '/')}"


PACKAGES = {
    "core": Package("br.com.brasilinterface", "packages/java"),
    "apis": Package("br.com.brasilinterface.apis", "packages/java/apis"),
}
WIDTH = 100
IND = "  "
SCALARS = {"string": "String", "bool": "boolean", "decimal": "String", "date": "String", "uf": "String", "int": "long"}
BOXED = {"boolean": "Boolean", "long": "Long"}
JAVA_FUNCTIONS = {0: "Supplier", 1: "Function", 2: "BiFunction"}
# One constant holds at most 65,535 bytes of UTF-8 (JVMS 4.4.7).
CHUNK = 60_000


def cls(d: model.Domain) -> str:
    """Return the Java class of a domain."""
    return names.module("java", d.id)


CLIENT_KEYS = {"baseUrl", "timeout", "userAgent"}


def own_options(d: model.Domain, f: model.Function) -> list[model.Option]:
    """Return the options a function takes beyond the client options, which every apis call takes (C-NET-5)."""
    return [o for o in f.options if d.package != "apis" or o.name not in CLIENT_KEYS]


def options_cls(d: model.Domain, f: model.Function) -> str:
    """Return the options type of a function.

    Core nests it in its domain class. An apis call with an option of its own has its own top-level type,
    which holds the client options too; the others share ClientOptions (C-NET-5).
    """
    if d.package != "apis":
        return f"{cls(d)}.{names.pascal(f.op)}Options"
    return f"{names.pascal(f.op)}Options" if own_options(d, f) else "ClientOptions"


def java_type(d: model.Domain, t: str) -> str:
    """Return the Java type of a contract type, boxed."""
    if t in SCALARS:
        return BOXED.get(SCALARS[t], SCALARS[t])
    if (item := model.inner(t, "list")) is not None:
        return f"List<{java_type(d, item)}>"
    if (item := model.inner(t, "optional")) is not None:
        return f"Optional<{java_type(d, item)}>"
    if (name := model.record_name(t)) is not None:
        return f"{cls(d)}.{name}"
    msg = f"java backend: no Java type for {t} in {d.id}"
    raise SystemExit(msg)


def imports(p: Package, types: set[str], extra: list[str]) -> list[str]:
    """Return the import lines, sorted as google-java-format sorts them."""
    return [f"import {i};" for i in sorted([*(f"{p.name}.{t}" for t in types), *extra])]


def shared_types(domains: list[model.Domain]) -> set[str]:
    """Return the classes of the library the two test files name: the clients, and the options types."""
    out = {cls(d) for d in domains}
    if any(d.package == "apis" for d in domains):
        out |= {options_cls(d, f) for d in domains for f in d.functions if f.options}
    return out


def option_line(o: model.Option, fn: str) -> list[str]:
    """Return the statement that sets one option.

    It breaks before `.ifPresent` when google-java-format would break it.
    An option the request leaves out keeps the library default.
    """
    name = names.camel(o.name)
    if o.enum_values:
        head = f'Adapter.choice("{fn}", o, "{o.name}", {names.pascal(o.name)}.class)'
    elif o.name == "uf":
        head = "Adapter.uf(o)"
    else:
        head = f'Adapter.{"flag" if o.type == "bool" else "string"}("{fn}", o, "{o.name}")'
    line = f"{head}.ifPresent(b::{name});"
    if len(f"{IND * 2}{line}") <= WIDTH:
        return [line]
    return [head, f"{IND * 2}.ifPresent(b::{name});"]


def options_lines(d: model.Domain, f: model.Function) -> list[str]:
    """Return the statements that read the options into `options`."""
    own = own_options(d, f)
    if d.package == "apis" and not own:
        return [f'var options = Adapter.clientOptions("{f.id}", o);']
    lines = [f"var b = {options_cls(d, f)}.builder();"]
    if d.package == "apis":
        lines.append(f'b.clientOptions(Adapter.clientOptions("{f.id}", o));')
    return [*lines, *(x for o in own for x in option_line(o, f.id)), "var options = b.build();"]


def argument(p: model.Param, i: int, fn: str) -> str:
    """Return the expression that reads argument i, for the function fn that errors name."""
    name = model.record_name(p["type"])
    if name is not None:
        return f'{names.camel(name)}("{fn}", args, {i})'
    reader = "number" if p["type"] == "int" else "uf" if p["name"] == "uf" else "text"
    return f"Adapter.{reader}(args, {i})"


def gen_cls(d: model.Domain) -> str:
    """Return the class of one area's dispatch: Generated<Area>."""
    return f"Generated{cls(d)}"


def pins_cls(d: model.Domain) -> str:
    """Return the class of one area's pins: Pins<Area>."""
    return f"Pins{cls(d)}"


def to_json(d: model.Domain, t: str, value: str) -> str:
    """Return the expression that turns a result into JSON values."""
    owner = gen_cls(d)
    if (item := model.inner(t, "optional")) is not None:
        name = model.record_name(item)
        mapped = value if name is None else f"{value}.map({owner}::{names.camel(name)}Json)"
        return f"Adapter.orNull({mapped})"
    if (item := model.inner(t, "list")) is not None and (name := model.record_name(item)) is not None:
        return f"{value}.stream().map({owner}::{names.camel(name)}Json).toList()"
    name = model.record_name(t)
    return value if name is None else f"{names.camel(name)}Json({value})"


def handler(d: model.Domain, f: model.Function) -> list[str]:
    """Return the private method that answers one function."""
    signature = [*(["List<?> args"] if f.params else []), *(["Map<?, ?> o"] if f.options else [])]
    head = f"private static @Nullable Object {handler_name(d, f)}({', '.join(signature)}) {{"
    args = [names.camel(p["name"]) for p in f.params]
    # Options come first: they are checked before the value (DEC-331).
    body = options_lines(d, f) if f.options else []
    body += [f"var {a} = {argument(p, i, f.id)};" for i, (a, p) in enumerate(zip(args, f.params, strict=True))]
    if f.options:
        args.append("options")
    call = f"{cls(d)}.{names.camel(f.op)}({', '.join(args)})"
    result = to_json(d, f.returns, "result")
    body += [f"return {call};"] if result == "result" else [f"var result = {call};", f"return {result};"]
    return [f"{IND}{head}", *(f"{IND * 2}{line}" for line in body), f"{IND}}}", ""]


def handler_name(d: model.Domain, f: model.Function) -> str:
    """Return the name of the method that answers one function."""
    return names.camel(d.id) + names.pascal(f.op)


def arm(d: model.Domain, f: model.Function) -> str:
    """Return the switch arm of one function."""
    args = [*(["args"] if f.params else []), *(["o"] if f.options else [])]
    return f'{IND * 3}case "{f.id}" -> {handler_name(d, f)}({", ".join(args)});'


def record_json(d: model.Domain, name: str) -> list[str]:
    """Return the method that turns one record into the JSON object the protocol expects."""
    puts = [f'json.put("{k}", {to_json(d, t, f"i.{names.camel(k)}()")});' for k, t in d.types[name].items()]
    return [
        f"{IND}private static Object {names.camel(name)}Json({cls(d)}.{name} i) {{",
        f"{IND * 2}Map<String, @Nullable Object> json = new LinkedHashMap<>();",
        *(f"{IND * 2}{line}" for line in puts),
        f"{IND * 2}return json;",
        f"{IND}}}",
        "",
    ]


def record_input(d: model.Domain, name: str) -> list[str]:
    """Return the method that builds one record from the JSON object of an argument."""
    fields = d.types[name]
    args: list[str] = []
    for k, t in fields.items():
        optional = model.inner(t, "optional") is not None
        args.append(f'Adapter.{"string" if optional else "field"}(json, "{k}")')
    return [
        f"{IND}private static {cls(d)}.{name} {names.camel(name)}(String fn, List<?> args, int index) {{",
        f"{IND * 2}var json = Adapter.object(fn, args, index, {cls(d)}.{name}.class);",
        f"{IND * 2}return new {cls(d)}.{name}(",
        *(f"{IND * 4}{a}{',' if i < len(args) - 1 else ');'}" for i, a in enumerate(args)),
        f"{IND}}}",
        "",
    ]


def option_keys(funcs: list[tuple[model.Domain, model.Function]]) -> list[str]:
    """Return the table of the option keys each function declares, sorted by function id (C-OPT-1)."""
    entries = sorted(((f.id, sorted(o.name for o in f.options)) for _, f in funcs), key=lambda e: e[0])
    items = [f"Map.entry({json.dumps(fn)}, Set.of({', '.join(json.dumps(k) for k in keys)}))" for fn, keys in entries]
    joined = ", ".join(items)
    head = f"{IND}static final Map<String, Set<String>> OPTION_KEYS ="
    # google-java-format: the whole field, then the call after the `=`, then the entries on one line, then one each.
    if len(f"{head} Map.ofEntries({joined});") <= WIDTH:
        body = [f"{head} Map.ofEntries({joined});"]
    elif len(f"{IND * 3}Map.ofEntries({joined});") <= WIDTH:
        body = [head, f"{IND * 3}Map.ofEntries({joined});"]
    elif len(f"{IND * 5}{joined});") <= WIDTH:
        body = [head, f"{IND * 3}Map.ofEntries(", f"{IND * 5}{joined});"]
    else:
        body = [head, f"{IND * 3}Map.ofEntries(", *(f"{IND * 5}{x}," for x in items[:-1]), f"{IND * 5}{items[-1]});"]
    doc = f"{IND}/** The option keys each function declares. The JSON boundary rejects any other (C-OPT-1). */"
    return [doc, *body, ""]


def area_file(p: Package, d: model.Domain) -> str:
    """Return Generated<Area>.java: the switch over the functions of one domain, with its helpers."""
    funcs = [(d, f) for f in d.functions]
    enums = {names.pascal(o.name) for f in d.functions for o in f.options if o.enum_values}
    body = [line for _, f in funcs for line in handler(d, f)]
    for name in model.records_in(d, [x["type"] for f in d.functions for x in f.params]):
        body += record_input(d, name)
    for name in model.records_in(d, [f.returns for f in d.functions]):
        body += record_json(d, name)
    extra = ["java.util.List", "java.util.Map", "java.util.Set", "org.jspecify.annotations.Nullable"]
    if "LinkedHashMap" in "\n".join(body):
        extra.append("java.util.LinkedHashMap")
    # The apis calls with an option of their own name their options type; the others use ClientOptions via Adapter.
    own = {options_cls(d, f) for f in d.functions if d.package == "apis" and own_options(d, f)}
    lines = [
        f"// {model.HEADER}",
        "",
        f"package {p.name}.conformance;",
        "",
        *imports(p, {cls(d), *enums, *own}, extra),
        "",
        f"/** The {d.id} functions: function id to native call with JSON adapters (PROTOCOL.md). */",
        f"final class {gen_cls(d)} {{",
        f"{IND}private {gen_cls(d)}() {{}}",
        "",
        *option_keys(funcs),
        f"{IND}static @Nullable Object dispatch(String fn, List<?> args, Map<?, ?> o) {{",
        f"{IND * 2}return switch (fn) {{",
        *(arm(d, f) for _, f in funcs),
        f'{IND * 3}default -> throw new IllegalArgumentException("unknown function: " + fn);',
        f"{IND * 2}}};",
        f"{IND}}}",
        "",
        *body[:-1],
        "}",
        "",
    ]
    return "\n".join(lines)


def index_file(p: Package, areas: list[model.Domain]) -> str:
    """Return Generated.java: the index that sends a function id to its area by the domain prefix (C-NAME-1)."""
    lines = [
        f"// {model.HEADER}",
        "",
        f"package {p.name}.conformance;",
        "",
        *imports(p, set(), ["java.util.List", "java.util.Map", "java.util.Set", "org.jspecify.annotations.Nullable"]),
        "",
        "/** Function id to native call with JSON adapters (PROTOCOL.md), routed by domain. */",
        "final class Generated {",
        f"{IND}private Generated() {{}}",
        "",
        f"{IND}static @Nullable Object dispatch(String fn, List<?> args, Map<?, ?> o) {{",
        f"{IND * 2}return switch (area(fn)) {{",
        *(f'{IND * 3}case "{d.id}" -> {gen_cls(d)}.dispatch(fn, args, o);' for d in areas),
        f'{IND * 3}default -> throw new IllegalArgumentException("unknown function: " + fn);',
        f"{IND * 2}}};",
        f"{IND}}}",
        "",
        f"{IND}/** The option keys a function declares. The JSON boundary rejects any other (C-OPT-1). */",
        f"{IND}static Set<String> optionKeys(String fn) {{",
        f"{IND * 2}return switch (area(fn)) {{",
        *(f'{IND * 3}case "{d.id}" -> {gen_cls(d)}.OPTION_KEYS.getOrDefault(fn, Set.of());' for d in areas),
        f"{IND * 3}default -> Set.of();",
        f"{IND * 2}}};",
        f"{IND}}}",
        "",
        f"{IND}private static String area(String fn) {{",
        f'{IND * 2}return fn.split("\\\\.", 2)[0];',
        f"{IND}}}",
        "}",
        "",
    ]
    return "\n".join(lines)


def pin_field(name: str, typ: str, target: str) -> list[str]:
    """Return one pin field, broken where google-java-format breaks one that is too long for a line."""
    head = f"{IND}static final {typ} {name} ="
    if len(f"{head} {target};") <= WIDTH:
        return [f"{head} {target};"]
    if len(head) <= WIDTH:
        return [head, f"{IND * 3}{target};"]
    return [f"{IND}static final {typ}", f"{IND * 3}{name} = {target};"]


def pin(d: model.Domain, f: model.Function, name: str, params: list[str]) -> tuple[list[str], str]:
    """Return the pin of one overload, and the functional interface it uses."""
    kind = JAVA_FUNCTIONS.get(len(params), f"Function{len(params)}")
    typ = f"{kind}<{', '.join([*params, java_type(d, f.returns)])}>"
    return pin_field(name, typ, f"{cls(d)}::{names.camel(f.op)}"), kind


def pins(d: model.Domain, f: model.Function) -> list[tuple[list[str], str]]:
    """Return one pin per overload: the one without options, and the one with options if any."""
    base = names.upper_snake(d.id + names.pascal(f.op))
    params = [java_type(d, p["type"]) for p in f.params]
    out = [pin(d, f, base, params)]
    if f.options:
        out.append(pin(d, f, f"{base}_WITH_OPTIONS", [*params, options_cls(d, f)]))
    return out


def wider_file(p: Package, arity: int) -> str:
    """Return FunctionN.java: a functional interface for more arguments than java.util.function has."""
    letters = [chr(ord("A") + i) for i in range(arity)]
    params = ", ".join(f"{x} {x.lower()}" for x in letters)
    lines = [
        f"// {model.HEADER}",
        "",
        f"package {p.name}.conformance;",
        "",
        f"/** A functional interface of {arity} arguments, which java.util.function does not have. */",
        f"interface Function{arity}<{', '.join(letters)}, R> {{",
        f"{IND}R apply({params});",
        "}",
        "",
    ]
    return "\n".join(lines)


def area_pins(p: Package, d: model.Domain) -> str:
    """Return Pins<Area>.java: one typed field per public overload of one domain."""
    found = [x for f in d.functions for x in pins(d, f)]
    body = [line for lines, _ in found for line in lines]
    kinds = {kind for _, kind in found}
    extra = [f"java.util.function.{k}" for k in JAVA_FUNCTIONS.values() if k in kinds]
    extra += [f"java.util.{t}" for t in ("List", "Optional") if any(f"{t}<" in line for line in body)]
    lines = [
        f"// {model.HEADER}",
        "",
        f"package {p.name}.conformance;",
        "",
        *imports(p, shared_types([d]), extra),
        "",
        "/** Signature pins: each public overload must match its spec signature. */",
        f"final class {pins_cls(d)} {{",
        f"{IND}private {pins_cls(d)}() {{}}",
        "",
        *body,
        "}",
        "",
    ]
    return "\n".join(lines)


def java_value(v: str | list[str]) -> str:
    """Return a data table value as a Java literal: a string, or a List.of of strings."""
    if isinstance(v, list):
        return f"List.of({', '.join(json.dumps(x, ensure_ascii=False) for x in v)})"
    return json.dumps(v, ensure_ascii=False)  # the text is UTF-8 in the source, as the text blocks are


def key_table(name: str, table: model.KeyTable) -> list[str]:
    """Return a table read by key as a Map field."""
    typ = "List<String>" if any(isinstance(v, list) for v in table.values.values()) else "String"
    entries = [f"{IND * 5}Map.entry({json.dumps(k)}, {java_value(v)})," for k, v in table.values.items()]
    entries[-1] = entries[-1][:-1] + ");"
    return [
        f"{IND}// {table.rule}",
        f"{IND}static final Map<String, {typ}> {name} =",
        f"{IND * 3}Map.ofEntries(",
        *entries,
        "",
    ]


def chunks(rows: list[str]) -> list[list[str]]:
    """Return the rows in groups that each fit in one string constant."""
    out: list[list[str]] = [[]]
    size = 0
    for row in rows:
        length = len(row.encode()) + 1
        if size + length > CHUNK:
            out.append([])
            size = 0
        out[-1].append(row)
        size += length
    return out


def wrap(row: str) -> list[str]:
    """Return the lines of one row, each within WIDTH. A broken line ends in a text block backslash."""
    room = WIDTH - len(IND * 5) - 1
    out: list[str] = []
    while len(row) > room:
        cut = row.rfind(" ", 1, room + 1)
        cut = cut if cut > 0 else room
        out.append(row[:cut] + "\\")
        row = row[cut:]
    # A text block drops the spaces at the end of a line, so the last one is written as \s (DEC-213).
    return [*out, (row[:-1] + "\\s") if row.endswith(" ") else row]


def row_table(name: str, table: model.RowTable) -> list[str]:
    """Return a table of rows as text: one row per line, `|` between cells, nothing for an absent cell."""
    lines = [
        f"{IND}// {table.rule}: {', '.join(table.columns)}",
        f"{IND}static final List<String> {name} =",
        f"{IND * 3}List.of(",
    ]
    for chunk in chunks(["|".join(model.cell_text(c) for c in r) for r in table.rows]):
        lines += [
            f'{IND * 5}"""',
            *(f"{IND * 5}{line}" for row in chunk for line in wrap(row)),
            f'{IND * 5}""",',
        ]
    lines[-1] = lines[-1][:-1] + ");"
    return [*lines, ""]


def data_file(p: Package, name: str, body: list[str]) -> str:
    """Return a file with one class of tables."""
    text = "\n".join(body)
    extra = [f"java.util.{t}" for t in ("List", "Map") if f"{t}<" in text]
    lines = [
        f"// {model.HEADER}",
        "",
        f"package {p.name};",
        "",
        *imports(p, set(), extra),
        "",
        "/** Data tables from the contracts `data` blocks (generated, see tools/codegen/langs/java.py). */",
        f"final class {name} {{",
        f"{IND}private {name}() {{}}",
        "",
        *body[:-1],
        "}",
        "",
    ]
    return "\n".join(lines)


def data(p: Package, domains: list[model.Domain]) -> dict[str, str]:
    """Return Data.java, and one class per large table, so its text loads only when it is used."""
    small: list[str] = []
    out: dict[str, str] = {}
    for d in domains:
        for key, table in d.tables.items():
            if isinstance(table, model.KeyTable):
                small += key_table(f"{names.upper_snake(d.id)}_{names.upper_snake(key)}", table)
            elif table.large:
                name = f"{names.pascal(d.id)}{names.pascal(key)}Data"
                out[f"{name}.java"] = data_file(p, name, row_table("ROWS", table))
            else:
                small += row_table(f"{names.upper_snake(d.id)}_{names.upper_snake(key)}", table)
    return {"Data.java": data_file(p, "Data", small), **out}


def render(domains: list[model.Domain]) -> dict[str, str]:
    """Return the Java files of both modules, keyed by path relative to the repo root."""
    out: dict[str, str] = {}
    for package, p in PACKAGES.items():
        own = [d for d in domains if d.package == package]
        areas = [d for d in own if d.functions]
        test = p.path("test")
        out[f"{test}/conformance/Generated.java"] = index_file(p, areas)
        kinds = {kind for d in areas for f in d.functions for _, kind in pins(d, f)}
        for n in range(3, 6):
            if f"Function{n}" in kinds:
                out[f"{test}/conformance/Function{n}.java"] = wider_file(p, n)
        for d in areas:
            out[f"{test}/conformance/{gen_cls(d)}.java"] = area_file(p, d)
            out[f"{test}/conformance/{pins_cls(d)}.java"] = area_pins(p, d)
        if any(d.tables for d in own):
            out.update({f"{p.path('main')}/{name}": text for name, text in data(p, own).items()})
    return out
