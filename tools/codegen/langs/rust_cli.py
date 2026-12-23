"""Rust CLI backend: the command table, the MCP tools and the dispatch for packages/rust/cli.

Writes packages/rust/cli/src/generated.rs. Every name, help text and MCP description the user
sees is computed here from the catalog, the contracts and the source list (C-NAME-6, C-PROV-5,
C-SIG-5). The dispatch is the only one in the workspace: the eval program calls it too. Argument
parsing, output, the MCP server and the helpers in call.rs are hand-written.
The output must already be rustfmt-clean: `make fmt` checks it and nothing reformats it here.
"""

import json
from typing import cast

from tools.codegen import names
from tools.codegen.langs import rust
from tools.codegen.langs._rust_cli_mcp import Row, mcp_tools_table
from tools.codegen.model import (
    HEADER,
    ROOT,
    Catalog,
    CatalogFunction,
    Domain,
    Function,
    Option,
    inner,
    record_name,
    records_in,
)

OUT = "packages/rust/cli/src/generated.rs"
# rustfmt keeps an array, or a struct literal's fields, on one line up to these widths.
ARRAY_WIDTH = 60
STRUCT_WIDTH = 18

# Intro of each grouped MCP tool. The function lines are added from the spec.
MCP_INTRO = {
    "validate": "Checks whether a value is valid, such as a Brazilian document number, a GTIN or an ISBN, check digits "
    "included, or whether a date is a holiday. A bad value gives false, not an error.",
    "format": "Formats a value the way it is displayed. Checks the shape only, not the check digits.",
    "parse": "Gives the canonical form of a value. Checks the shape only, not the check digits.",
    "generate": "Generates a random valid value. Test data only: never use the output as a real person's "
    "or company's document.",
    "inspect": "Gives details of a valid value. A value that is not valid gives an error, never partial details.",
    "lookup": "Finds records in the tables the library ships. A key that is not in the table gives null.",
    "convert": "Rewrites a value in another form.",
    "build": "Assembles a payload from its fields, given as one JSON object.",
    "api_call": "Calls a public Brazilian API over the network. "
    "Offered only when brasili mcp runs with --allow-network.",
}
# (idempotent, open_world); every tool is read-only and non-destructive.
MCP_ANNOTATIONS = {
    "validate": (True, False),
    "format": (True, False),
    "parse": (True, False),
    "generate": (False, False),
    "inspect": (True, False),
    "lookup": (True, False),
    "convert": (True, False),
    "build": (True, False),
    "api_call": (True, True),
}
# The option api_call strips from MCP input schemas; mcp.rs also refuses it at runtime.
STRIPPED_MCP_OPTION = "baseUrl"
# Scalar JSON Schema types by contract type.
JSON_TYPES = {
    "string": "string",
    "date": "string",
    "decimal": "string",
    "uf": "string",
    "bool": "boolean",
    "int": "integer",
}
# What a parameter or an option takes, by contract type. Every other type is text.
KINDS = {"bool": "Flag", "int": "Int"}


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
    for wrapper, form in (
        ("list", "array({0}.iter().map({1}))"),
        ("optional", "{0}.as_ref().map({1}).into()"),
    ):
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
        return f"let {var} = &{ident(d)}_{names.snake(name)}(&request.record({i})?)?;"
    return f"let {var} = request.{'int' if t == 'int' else 'text'}({i})?;"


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
    body = [argument(d, f, i) for i in range(len(args))]
    target = f"{m}::{names.snake(f.op)}"
    if f.options:
        fields = [names.snake(o.name) for o in f.options]
        body += [line for o in f.options for line in option_value(m, f, o)]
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
    """Return the call fn of one domain id: one arm per function of each half, then one fn per function.

    The arms are split from the fns so clippy's too_many_lines stays quiet.
    """
    out = [
        f"fn call_{rust.module_of(halves[0])}(op: &str, request: &Request) -> Result<Value, Failure> {{",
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


def header_lines(domains: list[Domain]) -> list[str]:
    """Return the imports and the struct declarations of generated.rs."""
    return [
        f"// {HEADER}",
        "",
        *rust.imports(domains, errors=False),
        "use serde_json::{Value, json};",
        "",
        "use crate::call::{Failure, Fields, Request, array};",
        "",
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
        "pub struct McpTool {",
        "    pub name: &'static str,",
        "    pub description: &'static str,",
        "    pub idempotent: bool,",
        "    pub open_world: bool,",
        "    pub input_schema: &'static str,",
        "    pub output_schema: &'static str,",
        "}",
        "",
    ]


def domains_table(domains: list[Domain]) -> list[str]:
    """Return the DOMAINS table."""
    out = ["pub const DOMAINS: &[DomainSpec] = &["]
    for [d, *_] in by_id(domains):
        out += [
            "    DomainSpec {",
            f"        cli_domain: {rs(names.kebab(d.id))},",
            f"        summary: {rs(d.contract['summary']['en'])},",
            "    },",
        ]
    return [*out, "];", ""]


def commands_table(rows: list[Row]) -> list[str]:
    """Return the COMMANDS table."""
    out = ["pub const COMMANDS: &[CommandSpec] = &["]
    for _, f, cli_domain, cli_op, prov in rows:
        out += command_lines(f, cli_domain, cli_op, prov)
    return [*out, "];", ""]


def call_lines(domains: list[Domain]) -> list[str]:
    """Return the `call` dispatch, which picks the domain fn for a spec function id."""
    out = [
        "/// Runs one spec function. The caller checks the option names.",
        "pub fn call(request: &Request) -> Result<Value, Failure> {",
        "    let (domain, op) = request.id.split_once('.').unwrap_or((request.id, \"\"));",
        "    match domain {",
    ]
    out.extend(
        f'        "{halves[0].id}" => call_{rust.module_of(halves[0])}(op, request),' for halves in by_id(domains)
    )
    return [*out, "        _ => Err(request.unknown()),", "    }", "}", ""]


def render(domains: list[Domain]) -> dict[str, str]:
    """Render generated.rs: the spec tables and the dispatch."""
    catalog = cast("Catalog", json.loads((ROOT / "spec/catalog/catalog.json").read_text()))
    cat_by_id = {f["id"]: f for f in catalog["functions"]}
    sources = cast("dict[str, list[dict[str, str]]]", json.loads((ROOT / "spec/catalog/sources.json").read_text()))
    titles = {s["id"]: s["title"] for s in sources["sources"]}
    rows: list[Row] = [
        (d, f, names.kebab(d.id), names.kebab(f.op), provenance(cat_by_id[f.id], titles))
        for d in domains
        for f in d.functions
    ]
    out = header_lines(domains) + domains_table(domains) + commands_table(rows) + mcp_tools_table(rows)
    out += call_lines(domains)
    for halves in by_id(domains):
        out += domain_lines(halves)
    for d in domains:
        out += record_lines(d)
    return {OUT: "\n".join(out).rstrip("\n") + "\n"}
