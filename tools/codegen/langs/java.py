"""Java backend: the conformance dispatch and the signature pins for packages/java.

Writes two files in the test sources of the package, so the library stays hand-written and the
eval program can see both:
- Generated.java: function id -> native call with JSON adapters (PROTOCOL.md), option builders
  from JSON, and record-to-JSON converters for result types.
- Pins.java: one package-private field per public overload, typed by its spec signature. A method
  reference to the wrong overload or return type fails to compile.

Java names come from naming.json: class = pascal(domain), method = camel(op), options record =
pascal(op) + "Options" nested in the class (F7), enum constants = UPPER_SNAKE. The output follows
google-java-format layout (100 columns, 2-space indent, continuation +4), so spotless passes.
"""

import json

from tools.codegen import model, names

PKG = "br.com.brasilinterface"
OUT = "packages/java/src/test/java/br/com/brasilinterface/conformance"
DATA_OUT = "packages/java/src/main/java/br/com/brasilinterface/Data.java"
WIDTH = 100
IND = "  "


def cls(d: model.Domain) -> str:
    """Return the Java class of a domain."""
    return names.pascal(d.id)


def options_cls(d: model.Domain, f: model.Function) -> str:
    """Return the options record of a function, nested in its domain class."""
    return f"{cls(d)}.{names.pascal(f.op)}Options"


def record_name(f: model.Function) -> str:
    """Return the record a `record<Name>` return type names."""
    return f.returns[len("record<") : -1]


def result_type(d: model.Domain, f: model.Function) -> str:
    """Return the Java type of a function's result."""
    if f.kind == "predicate":
        return "Boolean"
    if f.returns.startswith("record<"):
        return f"{cls(d)}.{record_name(f)}"
    return "String"


def option_value(o: model.Option) -> str:
    """Return the Java expression that reads one option from the request."""
    if o.enum_values:
        enum = names.pascal(o.name)
        return f'Adapter.choice(o, "{o.name}", {enum}.class, {enum}.{names.upper_snake(str(o.default))})'
    return f'Adapter.flag(o, "{o.name}", {str(o.default).lower()})'


def options_helper(d: model.Domain, f: model.Function) -> list[str]:
    """Return the private method that builds a function's options from the request."""
    typ = options_cls(d, f)
    setters = [f".{names.camel(o.name)}({option_value(o)})" for o in f.options]
    one = f"{IND * 2}return {typ}.builder(){''.join(setters)}.build();"
    if len(one) <= WIDTH:
        lines = [one]
    else:
        lines = [f"{IND * 2}return {typ}.builder()", *[f"{IND * 4}{s}" for s in setters]]
        lines.append(f"{IND * 4}.build();")
    head = f"{IND}private static {typ} {names.camel(d.id)}{names.pascal(f.op)}Options(Map<?, ?> o) {{"
    return [head, *lines, f"{IND}}}", ""]


def dispatch_arm(d: model.Domain, f: model.Function) -> str:
    """Return the switch arm that calls one function."""
    args = [f"Adapter.text(args, {i})" for i in range(len(f.params))]
    if f.options:
        args.append(f"{names.camel(d.id)}{names.pascal(f.op)}Options(o)")
    call = f"{cls(d)}.{names.camel(f.op)}({', '.join(args)})"
    if f.returns.startswith("record<"):
        call = f"{names.camel(record_name(f))}Json({call})"
    return f'{IND * 3}case "{f.id}" -> {call};'


def record_json(d: model.Domain, name: str, fields: dict[str, str]) -> list[str]:
    """Return the method that turns one record into the JSON map the protocol expects."""
    pairs = ", ".join(f'"{k}", i.{names.camel(k)}()' for k in fields)
    return [
        f"{IND}private static Map<String, Object> {names.camel(name)}Json({cls(d)}.{name} i) {{",
        f"{IND * 2}return Map.of({pairs});",
        f"{IND}}}",
        "",
    ]


def dispatch_file(domains: list[model.Domain]) -> str:
    """Return Generated.java: the switch over every function, with its helpers."""
    funcs = [(d, f) for d in domains for f in d.functions]
    enums = {names.pascal(o.name) for _, f in funcs for o in f.options if o.enum_values}
    imports = sorted({f"{PKG}.{cls(d)}" for d in domains} | {f"{PKG}.{e}" for e in enums})
    body: list[str] = []
    for d, f in funcs:
        if f.options:
            body += options_helper(d, f)
    for d in domains:
        returned = {record_name(f) for f in d.functions if f.returns.startswith("record<")}
        for name, fields in d.types.items():
            if name in returned:
                body += record_json(d, name, fields)
    lines = [
        f"// {model.HEADER}",
        "",
        f"package {PKG}.conformance;",
        "",
        *[f"import {i};" for i in imports],
        "import java.util.List;",
        "import java.util.Map;",
        "",
        "/** Function id to native call with JSON adapters (PROTOCOL.md). */",
        "final class Generated {",
        f"{IND}private Generated() {{}}",
        "",
        f"{IND}static Object dispatch(String fn, List<?> args, Map<?, ?> o) {{",
        f"{IND * 2}return switch (fn) {{",
        *[dispatch_arm(d, f) for d, f in funcs],
        f'{IND * 3}default -> throw new IllegalArgumentException("unknown function: " + fn);',
        f"{IND * 2}}};",
        f"{IND}}}",
        "",
        *body[:-1],
        "}",
        "",
    ]
    return "\n".join(lines)


def pin_field(name: str, typ: str, target: str) -> list[str]:
    """Return one pin field, wrapped after `=` when it is too long for one line."""
    one = f"{IND}static final {typ} {name} = {target};"
    if len(one) <= WIDTH:
        return [one]
    return [f"{IND}static final {typ} {name} =", f"{IND * 3}{target};"]


def pin_fields(d: model.Domain, f: model.Function) -> list[list[str]]:
    """Return one pin per overload: the one without options, and the one with options if any."""
    base = names.upper_snake(d.id + names.pascal(f.op))
    ret = result_type(d, f)
    target = f"{cls(d)}::{names.camel(f.op)}"
    if not f.params:
        head = f"Supplier<{ret}>"
    elif len(f.params) == 1:
        head = f"Function<String, {ret}>"
    else:
        head = f"BiFunction<String, String, {ret}>"
    pins = [pin_field(base, head, target)]
    if f.options:
        opt = options_cls(d, f)
        typ = f"Function<{opt}, {ret}>" if not f.params else f"BiFunction<String, {opt}, {ret}>"
        pins.append(pin_field(f"{base}_WITH_OPTIONS", typ, target))
    return pins


def pin_file(domains: list[model.Domain]) -> str:
    """Return Pins.java: one typed field per public overload."""
    imports = sorted({f"{PKG}.{cls(d)}" for d in domains})
    body: list[str] = []
    for d in domains:
        for f in d.functions:
            for pin in pin_fields(d, f):
                body += pin
    lines = [
        f"// {model.HEADER}",
        "",
        f"package {PKG}.conformance;",
        "",
        *[f"import {i};" for i in imports],
        "import java.util.function.BiFunction;",
        "import java.util.function.Function;",
        "import java.util.function.Supplier;",
        "",
        "/** Signature pins: each public overload must match its spec signature. */",
        "final class Pins {",
        f"{IND}private Pins() {{}}",
        "",
        *body,
        "}",
        "",
    ]
    return "\n".join(lines)


def is_list_table(block: model.DataTable) -> bool:
    """Return whether a data table's values are lists. Refuses a table that mixes both."""
    kinds = {isinstance(v, list) for v in block["values"].values()}
    if len(kinds) > 1:
        msg = "java backend: a data table mixes scalar and list values"
        raise SystemExit(msg)
    return kinds == {True}


def java_value(v: str | list[str]) -> str:
    """Return a data table value as a Java literal: a string, or a List.of of strings."""
    if isinstance(v, list):
        return f"List.of({', '.join(json.dumps(x) for x in v)})"
    return json.dumps(v)


def data_field(d: model.Domain, key: str, block: model.DataTable) -> list[str]:
    """Return one data table as a Map field, with its rule above it.

    A table of lists (cpfRegions) is `Map<String, List<String>>`.
    """
    name = f"{names.upper_snake(d.id)}_{names.upper_snake(key)}"
    typ = "List<String>" if is_list_table(block) else "String"
    entries = [f"{IND * 5}Map.entry({json.dumps(k)}, {java_value(v)})," for k, v in block["values"].items()]
    entries[-1] = entries[-1][:-1] + ");"
    return [
        f"{IND}// {block['rule']}",
        f"{IND}static final Map<String, {typ}> {name} =",
        f"{IND * 3}Map.ofEntries(",
        *entries,
        "",
    ]


def domain_tables(d: model.Domain) -> dict[str, model.DataTable]:
    """Return the `data` tables of a domain's contract, empty when it has none."""
    return d.contract.get("data", {})


def data_file(domains: list[model.Domain]) -> str:
    """Return Data.java: the contract `data` tables, in the library so hand-written code can read them."""
    tables = [block for d in domains for block in domain_tables(d).values()]
    body = [line for d in domains for key, block in domain_tables(d).items() for line in data_field(d, key, block)]
    imports = ["import java.util.List;"] if any(is_list_table(t) for t in tables) else []
    lines = [
        f"// {model.HEADER}",
        "",
        f"package {PKG};",
        "",
        *imports,
        "import java.util.Map;",
        "",
        "/** Data tables from the contracts `data` blocks (generated, see tools/codegen/langs/java.py). */",
        "final class Data {",
        f"{IND}private Data() {{}}",
        "",
        *body[:-1],
        "}",
        "",
    ]
    return "\n".join(lines)


def render(domains: list[model.Domain]) -> dict[str, str]:
    """Return the three Java files, keyed by path relative to the repo root."""
    return {
        f"{OUT}/Generated.java": dispatch_file(domains),
        f"{OUT}/Pins.java": pin_file(domains),
        DATA_OUT: data_file(domains),
    }
