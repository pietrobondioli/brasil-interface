"""Rust CLI backend: the command table, the MCP tools and the dispatch for packages/rust/cli.

Writes packages/rust/cli/src/generated.rs (the index: the `mod` line of each area, the joins of the area tables, the
MCP tools assembled from their members) and one packages/rust/cli/src/generated/<area>.rs per area: its domain row,
its commands, its MCP members, its call dispatch and its JSON adapters. Every name, help text and MCP
description the user sees is computed here from the catalog, the contracts and the source list (C-NAME-6, C-PROV-5,
C-SIG-5). The dispatch is the only one in the workspace: the eval program calls it too. Argument
parsing, output, the MCP server and the helpers in call.rs are hand-written.
The output must already be rustfmt-clean: `make fmt` checks it and nothing reformats it here.
"""

import json
import re
from typing import cast

from tools.codegen import names
from tools.codegen.langs import rust
from tools.codegen.langs._rust_cli_mcp import (
    MCP_ANNOTATIONS,
    MCP_ASSEMBLY,
    MCP_INTRO,
    json_schema,
    mcp_input_variant,
    struct_lines,
)
from tools.codegen.model import (
    HEADER,
    ROOT,
    CatalogFunction,
    Domain,
    Function,
    Option,
    catalog,
    inner,
    record_name,
    records_in,
)

OUT = "packages/rust/cli/src/generated.rs"
AREAS = "packages/rust/cli/src/generated"
# rustfmt keeps an array, or a struct literal's fields, on one line up to these widths.
ARRAY_WIDTH = 60
STRUCT_WIDTH = 18

# What a parameter or an option takes, by contract type. Every other type is text.
KINDS = {"bool": "Flag", "int": "Int"}

# (spec domain, spec function, CLI domain, CLI op, provenance text)
Row = tuple[Domain, Function, str, str, str]


def rs(text: str) -> str:
    """Return a Rust string literal. The JSON escapes used here are valid Rust escapes."""
    return json.dumps(text, ensure_ascii=False)


def provenance(cat: CatalogFunction, titles: dict[str, str]) -> str:
    """Return a function's provenance, with the titles of its sources."""
    listed = "; ".join(titles[s] for s in cat["sources"])
    return f"{cat['provenance']}, sources: {listed}" if listed else cat["provenance"]


def kind_of(t: str) -> str:
    """Return the `Kind` of a parameter or an option."""
    if t.startswith("record<"):
        return "Record"
    return KINDS.get(t, "Text")


def option_lines(o: Option, *, negated: bool = False) -> list[str]:
    """Return the OptionSpec literal of one option, one field per line. A negated bool is `--no-<name>`."""
    default = "" if o.default is None else str(o.default).lower() if o.type == "bool" else str(o.default)
    choices = ", ".join(rs(c) for c in o.enum_values)
    cli = ("no-" if negated else "") + names.kebab(o.name)
    kind = "Unset" if negated else kind_of(o.type)
    return [
        "OptionSpec {",
        f"    cli: {rs(cli)},",
        f"    json: {rs(names.camel(o.name))},",
        f"    kind: Kind::{kind},",
        f"    choices: &[{choices}],",
        f"    default: {rs(default)},",
        "},",
    ]


def param_lines(f: Function) -> list[str]:
    """Return the `params` field of a CommandSpec."""
    items = [f'("{p["name"]}", Kind::{kind_of(p["type"])})' for p in f.params]
    return rust.fit("params: &[", items, "],", ARRAY_WIDTH)


def option_specs(f: Function) -> list[tuple[Option, bool]]:
    """Return each OptionSpec of a function: a bool also gets its `--no-` form, negated True."""
    return [(o, negated) for o in f.options for negated in ((False, True) if o.type == "bool" else (False,))]


def command_lines(f: Function, cli_domain: str, cli_op: str, prov: str) -> list[str]:
    """Return the CommandSpec literal of one function."""
    summary = f.summary["en"]
    if f.kind == "generate" and "test data only" not in summary.lower():
        msg = f"{f.id}: a generate function's summary must say test data only"
        raise SystemExit(msg)
    help_text = f"{summary}\n\nProvenance: {prov}."
    lines = [
        "CommandSpec {",
        f"    id: {rs(f.id)},",
        f"    domain: {rs(f.domain)},",
        f"    op: {rs(f.op)},",
        f"    cli_domain: {rs(cli_domain)},",
        f"    cli_op: {rs(cli_op)},",
        *("    " + line for line in param_lines(f)),
        f"    summary: {rs(summary)},",
        f"    help: {rs(help_text)},",
        f"    mcp_tool: {rs(f.mcp_tool)},",
    ]
    specs = option_specs(f)
    if len(specs) == 1:
        # rustfmt writes a single element on the `&[` line.
        body = option_lines(specs[0][0], negated=specs[0][1])
        lines.append("    options: &[" + body[0])
        lines += ["    " + line for line in body[1:-1]]
        lines.append("    }],")
    elif specs:
        lines.append("    options: &[")
        lines += ["        " + line for o, negated in specs for line in option_lines(o, negated=negated)]
        lines.append("    ],")
    else:
        lines.append("    options: &[],")
    lines.append("},")
    return ["    " + line for line in lines]


def option_value(m: str, f: Function, o: Option) -> list[str]:
    """Return the lines that read one option into a variable of its Rust type."""
    var = names.snake(o.name)
    if o.enum_values:
        enum = f"{m}::{names.pascal(o.name)}"
        return [
            f'let {var} = match request.choice("{o.name}", "{o.default}")? {{',
            *(f'    "{v}" => {enum}::{names.pascal(v)},' for v in o.enum_values),
            f'    other => return Err(request.bad_choice("{o.name}", other)),',
            "};",
        ]
    if o.type == "bool":
        if o.default is True:
            return [f'let {var} = request.flag_or("{o.name}", true)?;']
        return [f'let {var} = request.flag("{o.name}")?;']
    if o.name == "timeout":
        return [f'let {var} = request.seconds("{o.name}")?;']
    if o.name == "uf":
        return [f'let {var} = request.option_uf("{o.name}", {uf_rule(f)})?;']
    if o.default is not None and f.kind != "network":
        msg = f"{f.id}: option {o.name} has a default the Rust options struct does not carry"
        raise SystemExit(msg)
    return [f'let {var} = request.option_text("{o.name}")?;']


def json_of(t: str, expr: str, m: str) -> str:
    """Return the expression that turns an owned Rust value of a contract type into JSON."""
    name = record_name(t)
    if name is not None:
        return f"{m}_{names.snake(name)}(&{expr})"
    for wrapper, form in (
        ("list", "array({0}.iter().map({1}))"),
        ("optional", "{0}.as_ref().map({1}).into()"),
    ):
        item = inner(t, wrapper)
        name = record_name(item) if item is not None else None
        if name is not None:
            return form.format(expr, f"{m}_{names.snake(name)}")
    return f"Value::from({expr})"


def uf_rule(f: Function) -> str:
    """Return the rule of a UF that is not text: the state domain has its own (state.R5), the rest C-NORM-9."""
    return '"state.R5"' if f.domain == "state" else '"C-NORM-9"'


def argument(d: Domain, f: Function, i: int) -> str:
    """Return the statement that reads argument i in the type its function takes."""
    t, var = f.params[i]["type"], names.snake(f.params[i]["name"])
    name = record_name(t)
    if name is not None:
        return f"let {var} = &{ident(d)}_{names.snake(name)}(&request.record({i})?)?;"
    if f.params[i]["name"] == "uf":
        return f"let {var} = request.uf({i}, {uf_rule(f)})?;"
    return f"let {var} = request.int({i});" if t == "int" else f"let {var} = request.text({i})?;"


def ident(d: Domain) -> str:
    """Return a domain's module name as an identifier. The apis half of a split domain (DEC-3) has its own."""
    return f"{rust.module_of(d)}_apis" if d.split == "apis" else rust.module_of(d)


def by_id(domains: list[Domain]) -> list[list[Domain]]:
    """Return the domains grouped by id: a split domain has one half per package, and one dispatch serves both."""
    groups: dict[str, list[Domain]] = {}
    for d in domains:
        groups.setdefault(d.id, []).append(d)
    return list(groups.values())


def call_fn(d: Domain, f: Function) -> str:
    """Return the name of the fn that runs one function of a domain."""
    return f"call_{ident(d)}_{names.snake(f.op)}"


def fallible(f: Function) -> bool:
    """Return whether the fn that runs a function reads its request or can fail."""
    return bool(f.params or f.options or f.can_fail)


def arm_call(d: Domain, f: Function) -> str:
    """Return the expression of a domain's match arm that runs one function."""
    return f"{call_fn(d, f)}(request)" if fallible(f) else f"Ok({call_fn(d, f)}())"


def op_fn_lines(d: Domain, f: Function) -> list[str]:
    """Return the fn that runs one function: one short statement per step, so rustfmt never wraps one."""
    m = rust.path_of(d)
    args = [names.snake(p["name"]) for p in f.params]
    # The first failing rule names the error: options, then the other arguments, then the value.
    order = [*range(1, len(args)), 0] if args else []
    body = [line for o in f.options for line in option_value(m, f, o)]
    body += [argument(d, f, i) for i in order]
    target = f"{m}::{names.snake(f.op)}"
    if f.options:
        fields = [names.snake(o.name) for o in f.options]
        body += rust.fit(f"let options = {rust.options_type(d, f, m)} {{", fields, "};", STRUCT_WIDTH, " ")
        target += "_with"
        args.append("options")
    body.append(f"let result = {target}({', '.join(args)}){'?' if f.can_fail else ''};")
    value = json_of(f.returns, "result", ident(d))
    if fallible(f):
        return [
            f"fn {call_fn(d, f)}(request: &Request) -> Result<Value, Failure> {{",
            *["    " + line for line in [*body, f"Ok({value})"]],
            "}",
            "",
        ]
    # Nothing here can fail, so the fn does not return a Result (clippy's unnecessary_wraps).
    return [f"fn {call_fn(d, f)}() -> Value {{", *["    " + line for line in [*body, value]], "}", ""]


def domain_lines(halves: list[Domain]) -> list[str]:
    """Return the call fn of one area (a domain id): one arm per function of each half, then one fn per function.

    The arms are split from the fns so clippy's too_many_lines stays quiet.
    """
    out = [
        "pub(super) fn call(op: &str, request: &Request) -> Result<Value, Failure> {",
        "    match op {",
        *(f'        "{f.op}" => {arm_call(d, f)},' for d in halves for f in d.functions),
        "        _ => Err(request.unknown()),",
        "    }",
        "}",
        "",
    ]
    for d in halves:
        for f in d.functions:
            out += op_fn_lines(d, f)
    return out


def to_json_fn(d: Domain, record: str) -> list[str]:
    """Return the fn that writes a returned record as JSON, with the spec's field names (C-NAME-5)."""
    out = [f"fn {ident(d)}_{names.snake(record)}(item: &{rust.path_of(d)}::{record}) -> Value {{", "    json!({"]
    for name, t in d.types[record].items():
        field = f"item.{rust.field(name)}"
        value = json_of(t, field, ident(d))
        out.append(f'        "{name}": {field if value.startswith("Value::from") else value},')
    return [*out, "    })", "}", ""]


def from_json_fn(d: Domain, record: str) -> list[str]:
    """Return the fn that reads a record argument. A field the record does not have is refused (C-OPT-1)."""
    fields = d.types[record]
    out = [
        f"fn {ident(d)}_{names.snake(record)}(fields: &Fields) -> Result<{rust.path_of(d)}::{record}, Failure> {{",
        *("    " + line for line in rust.fit("fields.only(&[", [f'"{n}"' for n in fields], "])?;", ARRAY_WIDTH)),
        f"    Ok({rust.path_of(d)}::{record} {{",
    ]
    for name, t in fields.items():
        if inner(t, "optional") is not None:
            out.append(f'        {rust.field(name)}: fields.optional("{name}")?,')
        else:
            out.append(f'        {rust.field(name)}: fields.required("{name}"),')
    return [*out, "    })", "}", ""]


def record_lines(d: Domain) -> list[str]:
    """Return the JSON adapter of every record a function returns or takes."""
    out: list[str] = []
    for record in records_in(d, [f.returns for f in d.functions]):
        out += to_json_fn(d, record)
    for record in records_in(d, [p["type"] for f in d.functions for p in f.params]):
        out += from_json_fn(d, record)
    return out


def table(name: str, ty: str, entries: list[list[str]]) -> list[str]:
    """Return a const slice of one type. rustfmt writes a single element on the `&[` line, with its body dedented."""
    head = f"pub const {name}: &[{ty}] = &["
    if not entries:
        return [f"{head}];", ""]
    if len(entries) == 1:
        first, *rest = entries[0]
        return [f"{head}{first.lstrip()}", *(line[4:] for line in rest[:-1]), "}];", ""]
    return [head, *(line for entry in entries for line in entry), "];", ""]


def domains_table(domains: list[Domain]) -> list[str]:
    """Return the DOMAINS row of the given domains."""
    entries = [
        [
            "    DomainSpec {",
            f"        cli_domain: {rs(names.kebab(d.id))},",
            f"        summary: {rs(d.contract['summary']['en'])},",
            "    },",
        ]
        for d in domains
    ]
    return table("DOMAINS", "DomainSpec", entries)


def commands_table(rows: list[Row]) -> list[str]:
    """Return the COMMANDS rows of one area."""
    return table(
        "COMMANDS",
        "CommandSpec",
        [command_lines(f, cli_domain, cli_op, prov) for _, f, cli_domain, cli_op, prov in rows],
    )


def compact_json(value: dict[str, object]) -> str:
    """Serialize a JSON schema compactly as a Rust string literal."""
    return rs(json.dumps(value, ensure_ascii=False, separators=(",", ":")))


def mcp_members_table(rows: list[Row]) -> list[str]:
    """Return the MCP_MEMBERS rows of one area: each function's description line and its schemas as JSON text."""
    entries: list[list[str]] = []
    for d, f, _, _, prov in rows:
        args = ", ".join(p["name"] for p in f.params)
        line = f"- {f.id}({args}): {f.summary['en']} Provenance: {prov}."
        output = json_schema(f.returns, d, is_output=True)
        entries.append(
            [
                "    McpMember {",
                f"        tool: {rs(f.mcp_tool)},",
                f"        line: {rs(line)},",
                f"        input: {compact_json(mcp_input_variant(d, f))},",
                f"        output: {compact_json(output)},",
                f"        object: {str(output.get('type') == 'object').lower()},",
                "    },",
            ]
        )
    return table("MCP_MEMBERS", "McpMember", entries)


def mcp_headers_lines() -> list[str]:
    """Return MCP_HEADERS: one per tool, in MCP_INTRO order. The tool list does not depend on the areas."""
    out = ["const MCP_HEADERS: &[McpHeader] = &["]
    for tool, intro in MCP_INTRO.items():
        idempotent, open_world = MCP_ANNOTATIONS[tool]
        out += [
            "    McpHeader {",
            f"        name: {rs(tool)},",
            f"        intro: {rs(intro)},",
            f"        idempotent: {str(idempotent).lower()},",
            f"        open_world: {str(open_world).lower()},",
            "    },",
        ]
    return [*out, "];", ""]


def call_lines(domains: list[Domain]) -> list[str]:
    """Return the `call` dispatch, which picks the domain fn for a spec function id."""
    out = [
        "/// Runs one spec function. The caller checks the option names.",
        "pub fn call(request: &Request) -> Result<Value, Failure> {",
        "    let (domain, op) = request.id.split_once('.').unwrap_or((request.id, \"\"));",
        "    match domain {",
    ]
    out.extend(f'        "{d.id}" => {rust.module_of(d)}::call(op, request),' for d, *_ in by_id(domains))
    return [*out, "        _ => Err(request.unknown()),", "    }", "}", ""]


def used(word: str, text: str) -> bool:
    """Return True when a Rust identifier appears in the text."""
    return re.search(rf"\b{word}\b", text) is not None


def area_imports(halves: list[Domain], body: str) -> list[str]:
    """Return the use lines of one area: only the names its body uses, in rustfmt's order.

    The apis half of a split domain (DEC-3) is written with its full path, so only the core half's module is imported.
    """
    # rustfmt sorts crate:: paths before the other crates.
    calls = [n for n in ("Failure", "Fields", "Request") if used(n, body)] + (["array"] if "array(" in body else [])
    out = rust.use_lines("crate::call", calls)
    generated = ("CommandSpec", "DomainSpec", "Kind", "McpMember", "OptionSpec")
    out += rust.use_lines("crate::generated", [n for n in generated if used(n, body)])
    for d in sorted(halves, key=lambda h: rust.CRATES[h.package]):
        m = rust.module_of(d)
        crate_items = [
            *(["ClientOptions"] if d.package == "apis" and re.search(r"(?<!::)\bClientOptions\b", body) else []),
            *([m] if d.split != "apis" and re.search(rf"(?<!::)\b{m}::", body) else []),
        ]
        out += rust.use_lines(rust.CRATES[d.package], crate_items) if crate_items else []
    out += rust.use_lines("serde_json", ["Value", *(["json"] if "json!" in body else [])])
    return out


def area_file(halves: list[Domain], rows: list[Row]) -> str:
    """Return the generated file of one area (a domain id, both halves of a split one): tables, dispatch, adapters."""
    body = (
        "\n".join(
            [
                *domains_table(halves[:1]),
                *commands_table(rows),
                *mcp_members_table(rows),
                *domain_lines(halves),
                *(line for d in halves for line in record_lines(d)),
            ]
        ).rstrip("\n")
        + "\n"
    )
    return "\n".join([f"// {HEADER}", "", *area_imports(halves, body), "", body])


def index_file(domains: list[Domain]) -> str:
    """Return the index: one `mod` line per area, one line per area in each join, the MCP tools and the dispatch."""
    out = [
        f"// {HEADER}",
        "",
        "use crate::call::{Failure, Request};",
        "use crate::explain;",
        "use serde_json::Value;",
        "use std::sync::LazyLock;",
        "",
        *(f"mod {rust.module_of(d)};" for d, *_ in by_id(domains)),
        "",
        *struct_lines(),
    ]
    for name, ty in (("DOMAINS", "DomainSpec"), ("COMMANDS", "CommandSpec"), ("MCP_MEMBERS", "McpMember")):
        areas = [f"    {rust.module_of(d)}::{name}," for d, *_ in by_id(domains)]
        out += [f"pub const {name}: &[&[{ty}]] = &[", *areas, "];", ""]
    out += [*mcp_headers_lines(), MCP_ASSEMBLY, *call_lines(domains)]
    return "\n".join(out).rstrip("\n") + "\n"


def render(domains: list[Domain]) -> dict[str, str]:
    """Render the index and one file per area: the spec tables, the MCP members and the dispatch."""
    cat_by_id = {f["id"]: f for f in catalog()["functions"]}
    sources = cast("dict[str, list[dict[str, str]]]", json.loads((ROOT / "spec/catalog/sources.json").read_text()))
    titles = {s["id"]: s["title"] for s in sources["sources"]}
    rows: list[Row] = [
        (d, f, names.kebab(d.id), names.kebab(f.op), provenance(cat_by_id[f.id], titles))
        for d in domains
        for f in d.functions
    ]
    files = {
        f"{AREAS}/{rust.module_of(halves[0])}.rs": area_file(halves, [r for r in rows if r[0] in halves])
        for halves in by_id(domains)
    }
    return {OUT: index_file(domains), **files}
