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
    return names.pascal(d.id)


def options_cls(d: model.Domain, f: model.Function) -> str:
    return f"{cls(d)}.{names.pascal(f.op)}Options"


def record_name(f: model.Function) -> str:
    return f.returns[len("record<") : -1]


def result_type(d: model.Domain, f: model.Function) -> str:
    if f.kind == "predicate":
        return "Boolean"
    if f.returns.startswith("record<"):
        return f"{cls(d)}.{record_name(f)}"
    return "String"


def option_value(o: model.Option) -> str:
    if o.enum_values:
        enum = names.pascal(o.name)
        return f'Adapter.choice(o, "{o.name}", {enum}.class, {enum}.{names.upper_snake(o.default)})'
    return f'Adapter.flag(o, "{o.name}", {str(o.default).lower()})'


def options_helper(d: model.Domain, f: model.Function) -> list[str]:
    """`private static <Options> <domain><Op>Options(Map<?, ?> o)`: the options from JSON."""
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
    args = [f"Adapter.text(args, {i})" for i in range(len(f.params))]
    if f.options:
        args.append(f"{names.camel(d.id)}{names.pascal(f.op)}Options(o)")
    call = f"{cls(d)}.{names.camel(f.op)}({', '.join(args)})"
    if f.returns.startswith("record<"):
        call = f"{names.camel(record_name(f))}Json({call})"
    return f'{IND * 3}case "{f.id}" -> {call};'


def record_json(d: model.Domain, name: str, fields: dict) -> list[str]:
    pairs = ", ".join(f'"{k}", i.{names.camel(k)}()' for k in fields)
    return [
        f"{IND}private static Map<String, Object> {names.camel(name)}Json({cls(d)}.{name} i) {{",
        f"{IND * 2}return Map.of({pairs});",
        f"{IND}}}",
        "",
    ]


def dispatch_file(domains: list[model.Domain]) -> str:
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
    one = f"{IND}static final {typ} {name} = {target};"
    if len(one) <= WIDTH:
        return [one]
    return [f"{IND}static final {typ} {name} =", f"{IND * 3}{target};"]


def pin_fields(d: model.Domain, f: model.Function) -> list[list[str]]:
    """One pin per overload: the one without options, and the one with options if the op has any."""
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
        ins = "String, " if f.params else ""
        typ = f"Function<{opt}, {ret}>" if not f.params else f"BiFunction<String, {opt}, {ret}>"
        assert ins or not f.params
        pins.append(pin_field(f"{base}_WITH_OPTIONS", typ, target))
    return pins


def pin_file(domains: list[model.Domain]) -> str:
    imports = sorted({f"{PKG}.{cls(d)}" for d in domains})
    body: list[str] = []
    for d in domains:
        for f in d.functions:
            for pin in pin_fields(d, f):
                body += pin
    lines = [
        f"// {model.HEADER}",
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


def is_list_table(block: dict) -> bool:
    kinds = {isinstance(v, list) for v in block["values"].values()}
    if len(kinds) > 1:
        raise SystemExit("java backend: a data table mixes scalar and list values")
    return kinds == {True}


def java_value(v) -> str:
    if isinstance(v, list):
        return f"List.of({', '.join(json.dumps(x) for x in v)})"
    return json.dumps(v)


def data_field(d: model.Domain, key: str, block: dict) -> list[str]:
    """`static final Map<String, String> VOTER_ID_UF_CODES = Map.ofEntries(...)`, with its rule.

    A table of lists (cpfRegions) is `Map<String, List<String>>`."""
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


def data_file(domains: list[model.Domain]) -> str:
    """The contract `data` tables, in the library so the hand-written code can read them."""
    tables = [block for d in domains for block in d.contract.get("data", {}).values()]
    body = [line for d in domains for key, block in d.contract.get("data", {}).items() for line in data_field(d, key, block)]
    lines = [
        f"// {model.HEADER}",
        f"package {PKG};",
        "",
        *(["import java.util.List;"] if any(is_list_table(t) for t in tables) else []),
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
    return {
        f"{OUT}/Generated.java": dispatch_file(domains),
        f"{OUT}/Pins.java": pin_file(domains),
        DATA_OUT: data_file(domains),
    }
