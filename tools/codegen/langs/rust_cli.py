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
from tools.codegen.langs._rust_cli_mcp import MCP_ANNOTATIONS, MCP_ASSEMBLY, MCP_INTRO, json_schema, mcp_input_variant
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
    if o.default is not None and f.kind != "network":
        msg = f"{f.id}: option {o.name} has a default the Rust options struct does not carry"
        raise SystemExit(msg)
    return [f'let {var} = request.option_text("{o.name}")?;']


def json_of(t: str, expr: str, m: str) -> str:
    """Return the expression that turns an owned Rust value of a contract type into JSON."""
    name = record_name(t)
    if name is not None:
        return f"{m}_{names.snake(name)}(&{expr})"
    for wrapper, form in (("list", "{0}.iter().map({1}).collect::<Value>()"), ("optional", "{0}.as_ref().map({1}).into()")):
        item = inner(t, wrapper)
        name = record_name(item) if item is not None else None
        if name is not None:
            return form.format(expr, f"{m}_{names.snake(name)}")
    return f"Value::from({expr})"


def argument(d: Domain, f: Function, i: int) -> str:
    """Return the statement that reads argument i in the type its function takes."""
    t, var = f.params[i]["type"], names.snake(f.params[i]["name"])
    name = record_name(t)
    if name is not None:
        return f"let {var} = &{rust.module_of(d)}_{names.snake(name)}(&request.record({i})?)?;"
    return f"let {var} = request.{'int' if t == 'int' else 'text'}({i})?;"


def arm_lines(d: Domain, f: Function) -> list[str]:
    """Return one match arm of a domain dispatch fn: one short statement per step, so rustfmt never wraps one."""
    m = rust.module_of(d)
    args = [names.snake(p["name"]) for p in f.params]
    body = [argument(d, f, i) for i in range(len(args))]
    target = f"{m}::{names.snake(f.op)}"
    if f.options:
        fields = [names.snake(o.name) for o in f.options]
        body += [line for o in f.options for line in option_value(m, f, o)]
        body += rust.fit(f"let options = {rust.options_type(d, f)} {{", fields, "};", STRUCT_WIDTH, " ")
        target += "_with"
        args.append("options")
    body.append(f"let result = {target}({', '.join(args)}){'?' if f.can_fail else ''};")
    body.append(f"Ok({json_of(f.returns, 'result', m)})")
    return [f'        "{f.op}" => {{', *["            " + line for line in body], "        }"]


def domain_lines(d: Domain) -> list[str]:
    """Return the call fn of one area: one arm per function."""
    out = [
        "pub(super) fn call(op: &str, request: &Request) -> Result<Value, Failure> {",
        "    match op {",
    ]
    for f in d.functions:
        out += arm_lines(d, f)
    return [*out, "        _ => Err(request.unknown()),", "    }", "}", ""]


def to_json_fn(d: Domain, record: str) -> list[str]:
    """Return the fn that writes a returned record as JSON, with the spec's field names (C-NAME-5)."""
    m = rust.module_of(d)
    out = [f"fn {m}_{names.snake(record)}(item: &{m}::{record}) -> Value {{", "    json!({"]
    for name, t in d.types[record].items():
        field = f"item.{rust.field(name)}"
        value = json_of(t, field, m)
        out.append(f'        "{name}": {field if value.startswith("Value::from") else value},')
    return [*out, "    })", "}", ""]


def from_json_fn(d: Domain, record: str) -> list[str]:
    """Return the fn that reads a record argument. A field the record does not have is refused (C-OPT-1)."""
    m = rust.module_of(d)
    fields = d.types[record]
    out = [
        f"fn {m}_{names.snake(record)}(fields: &Fields) -> Result<{m}::{record}, Failure> {{",
        *("    " + line for line in rust.fit("fields.only(&[", [f'"{n}"' for n in fields], "])?;", ARRAY_WIDTH)),
        f"    Ok({m}::{record} {{",
    ]
    for name, t in fields.items():
        read = "optional" if inner(t, "optional") is not None else "required"
        out.append(f'        {rust.field(name)}: fields.{read}("{name}")?,')
    return [*out, "    })", "}", ""]


def record_lines(d: Domain) -> list[str]:
    """Return the JSON adapter of every record a function returns or takes."""
    out: list[str] = []
    for record in records_in(d, [f.returns for f in d.functions]):
        out += to_json_fn(d, record)
    for record in records_in(d, [p["type"] for f in d.functions for p in f.params]):
        out += from_json_fn(d, record)
    return out


def struct_lines() -> list[str]:
    """Return the struct declarations of the index generated.rs."""
    return [
        "/// What an argument or an option takes.",
        "#[derive(Clone, Copy, PartialEq, Eq)]",
        "pub enum Kind {",
        "    Text,",
        "    Int,",
        "    Record,",
        "    Flag,",
        "    Unset,",
        "}",
        "",
        "/// One option of a command. `json` is the spec name (C-NAME-5). `choices` is empty when any value goes.",
        "pub struct OptionSpec {",
        "    pub cli: &'static str,",
        "    pub json: &'static str,",
        "    pub kind: Kind,",
        "    pub choices: &'static [&'static str],",
        "    pub default: &'static str,",
        "}",
        "",
        "/// One domain: its CLI group name and the summary its help shows.",
        "pub struct DomainSpec {",
        "    pub cli_domain: &'static str,",
        "    pub summary: &'static str,",
        "}",
        "",
        "/// One function, as a CLI command and as a member of an MCP tool.",
        "pub struct CommandSpec {",
        "    pub id: &'static str,",
        "    pub domain: &'static str,",
        "    pub op: &'static str,",
        "    pub cli_domain: &'static str,",
        "    pub cli_op: &'static str,",
        "    pub params: &'static [(&'static str, Kind)],",
        "    pub summary: &'static str,",
        "    pub help: &'static str,",
        "    pub mcp_tool: &'static str,",
        "    pub options: &'static [OptionSpec],",
        "}",
        "",
        "/// An MCP tool, its description, annotations and JSON schemas.",
        "/// An MCP tool's name, intro and annotations. Its functions come from the areas (`MCP_MEMBERS`).",
        "pub struct McpHeader {",
        "    pub name: &'static str,",
        "    pub intro: &'static str,",
        "    pub idempotent: bool,",
        "    pub open_world: bool,",
        "}",
        "",
        "/// One function's part of an MCP tool: its line of the description and its schemas, as JSON text.",
        "pub struct McpMember {",
        "    pub tool: &'static str,",
        "    pub line: &'static str,",
        "    pub input: &'static str,",
        "    pub output: &'static str,",
        "    pub object: bool,",
        "}",
        "",
        "/// An MCP tool, its description, annotations and JSON schemas.",
        "pub struct McpTool {",
        "    pub name: &'static str,",
        "    pub description: String,",
        "    pub idempotent: bool,",
        "    pub open_world: bool,",
        "    pub input_schema: String,",
        "    pub output_schema: String,",
        "}",
        "",
    ]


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


def mcp_members_table(d: Domain, rows: list[Row]) -> list[str]:
    """Return the MCP_MEMBERS rows of one area: each function's description line and its schemas as JSON text."""
    entries: list[list[str]] = []
    for _, f, _, _, prov in rows:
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
    out.extend(f'        "{d.id}" => {rust.module_of(d)}::call(op, request),' for d in domains)
    return [*out, "        _ => Err(request.unknown()),", "    }", "}", ""]


def used(word: str, text: str) -> bool:
    """Return True when a Rust identifier appears in the text."""
    return re.search(rf"\b{word}\b", text) is not None


def area_imports(d: Domain, body: str) -> list[str]:
    """Return the use lines of one area: only the names its body uses, in rustfmt's order."""
    m = rust.module_of(d)
    crate_items = [
        *(["ClientOptions"] if d.package == "apis" and used("ClientOptions", body) else []),
        *([m] if re.search(rf"\b{m}::", body) else []),
    ]
    # rustfmt sorts crate:: paths before the other crates.
    out = rust.use_lines("crate::call", [n for n in ("Failure", "Fields", "Request") if used(n, body)])
    generated = ("CommandSpec", "DomainSpec", "Kind", "McpMember", "OptionSpec")
    out += rust.use_lines("crate::generated", [n for n in generated if used(n, body)])
    out += rust.use_lines(rust.CRATES[d.package], crate_items) if crate_items else []
    out += rust.use_lines("serde_json", ["Value", *(["json"] if "json!" in body else [])])
    return out


def area_file(d: Domain, rows: list[Row]) -> str:
    """Return the generated file of one area: its tables, its dispatch and its adapters."""
    body = (
        "\n".join(
            [
                *domains_table([d]),
                *commands_table(rows),
                *mcp_members_table(d, rows),
                *domain_lines(d),
                *record_lines(d),
            ]
        ).rstrip("\n")
        + "\n"
    )
    return "\n".join([f"// {HEADER}", "", *area_imports(d, body), "", body])


def index_file(domains: list[Domain]) -> str:
    """Return the index: one `mod` line per area, one line per area in each join, the MCP tools and the dispatch."""
    out = [
        f"// {HEADER}",
        "",
        "use crate::call::{Failure, Request};",
        "use serde_json::Value;",
        "use std::sync::LazyLock;",
        "",
        *(f"mod {rust.module_of(d)};" for d in domains),
        "",
        *struct_lines(),
    ]
    for name, ty in (("DOMAINS", "DomainSpec"), ("COMMANDS", "CommandSpec"), ("MCP_MEMBERS", "McpMember")):
        out += [f"pub const {name}: &[&[{ty}]] = &[", *(f"    {rust.module_of(d)}::{name}," for d in domains), "];", ""]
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
    files = {f"{AREAS}/{rust.module_of(d)}.rs": area_file(d, [r for r in rows if r[0] is d]) for d in domains}
    return {OUT: index_file(domains), **files}
