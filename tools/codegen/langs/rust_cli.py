"""Rust CLI backend: command table, API table, MCP tools and dispatch for packages/rust/cli.

Writes packages/rust/cli/src/generated.rs. Every name, help text and MCP description the user
sees is computed here from the catalog, the contracts and the source list (C-NAME-6, C-PROV-5,
C-SIG-5). Argument parsing, output, the MCP server and the helpers in call.rs are hand-written.
The output must already be rustfmt-clean: `make fmt` checks it and nothing reformats it here.
"""

import json
from typing import cast

from tools.codegen import names
from tools.codegen.model import HEADER, ROOT, Catalog, CatalogFunction, Domain, Function, Option

OUT = "packages/rust/cli/src/generated.rs"

# API ops that have a client method in packages/rust/apis. Other catalog ops are not in the CLI yet.
API_METHODS = {
    "ibge.listStates": "list_states",
    "ibge.listRegions": "list_regions",
    "ibge.listMunicipalities": "list_municipalities",
    "ibge.getMunicipality": "get_municipality",
}
# Network functions are `doc: pending`, so the spec gives no arguments yet (spec-draft/apis/ibge proposal).
API_ARGS = {"ibge.listMunicipalities": ["uf"], "ibge.getMunicipality": ["code"]}
# The catalog has no summaries for API ops; these are the CLI help texts (spec gap, reported).
API_HELP = {
    "ibge.listStates": "List the Brazilian states (UF), with their regions.",
    "ibge.listRegions": "List the five Brazilian regions.",
    "ibge.listMunicipalities": "List the municipalities of one UF.",
    "ibge.getMunicipality": "Look up a municipality by IBGE code. Prints null if the code is unknown.",
}
# Intro of each grouped MCP tool. The function lines are added from the spec.
MCP_INTRO = {
    "validate": "Checks whether a Brazilian document number is valid, check digits included. "
    "A bad value gives false, not an error.",
    "format": "Formats a value with the document's display mask. Checks the shape only, not the check digits.",
    "parse": "Gives the canonical form of a value. Checks the shape only, not the check digits.",
    "generate": "Generates a random valid value. Test data only: never use the output as a real person's "
    "or company's document.",
    "inspect": "Gives details of a valid value. A value that is not valid gives an error, never partial details.",
    "api_call": "Calls a public Brazilian API over the network. "
    "Offered only when brasili mcp runs with --allow-network.",
}
GROUPED_TOOLS = ["validate", "format", "parse", "generate", "inspect"]

# (spec function, CLI domain, CLI op, provenance text)
Row = tuple[Function, str, str, str]


def rs(text: str) -> str:
    """Return a Rust string literal. The JSON escapes used here are valid Rust escapes."""
    return json.dumps(text, ensure_ascii=False)


def provenance(cat: CatalogFunction, titles: dict[str, str]) -> str:
    """Return a function's provenance, with the titles of its sources."""
    listed = "; ".join(titles[s] for s in cat["sources"])
    return f"{cat['provenance']}, sources: {listed}" if listed else cat["provenance"]


def option_lines(o: Option) -> list[str]:
    """Return the OptionSpec literal of one option, one field per line."""
    default = str(o.default).lower() if o.type == "bool" else str(o.default)
    choices = ", ".join(rs(c) for c in o.enum_values)
    return [
        "OptionSpec {",
        f"    cli: {rs(names.kebab(o.name))},",
        f"    json: {rs(names.camel(o.name))},",
        f"    choices: &[{choices}],",
        f"    default: {rs(default)},",
        "},",
    ]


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
        f"    takes_value: {'true' if f.params else 'false'},",
        f"    summary: {rs(summary)},",
        f"    help: {rs(help_text)},",
        f"    mcp_tool: {rs(f.mcp_tool)},",
    ]
    if len(f.options) == 1:
        # rustfmt writes a single element on the `&[` line.
        body = option_lines(f.options[0])
        lines.append("    options: &[" + body[0])
        lines += ["    " + line for line in body[1:-1]]
        lines.append("    }],")
    elif f.options:
        lines.append("    options: &[")
        lines += ["        " + line for o in f.options for line in option_lines(o)]
        lines.append("    ],")
    else:
        lines.append("    options: &[],")
    lines.append("},")
    return ["    " + line for line in lines]


def arm_lines(m: str, f: Function) -> list[str]:
    """Return one match arm of a domain dispatch fn, indented for `match op`."""
    base = names.snake(f.op)
    value = ["value"] if f.params else []
    body: list[str] = []
    for o in f.options:
        var = names.snake(o.name)
        if o.type == "bool":
            default = str(o.default).lower()
            body.append(f'let {var} = call::flag("{f.id}", options, "{o.name}", {default})?;')
        else:
            body.append(f'let {var} = call::choice("{f.id}", options, "{o.name}")?')
            body[-1] += f'.unwrap_or("{o.default}");'
            body.append(f"let {var} = match {var} {{")
            body.extend(f'    "{v}" => {m}::{names.pascal(o.name)}::{names.pascal(v)},' for v in o.enum_values)
            body.append(f'    _ => return Err(call::bad_choice("{f.id}")),')
            body.append("};")
    if f.options:
        opts_type = f"{m}::{names.pascal(f.op)}Options"
        fields = ", ".join(names.snake(o.name) for o in f.options)
        body.append(f"let settings = {opts_type} {{ {fields} }};")
        call = f"{m}::{base}_with({', '.join([*value, 'settings'])})"
    else:
        call = f"{m}::{base}({', '.join(value)})"
    if f.kind in ("predicate", "generate"):
        expr = f"Ok(Value::from({call}))"
    elif f.returns.startswith("record<"):
        record = f.returns[len("record<") : -1]
        expr = f"{call}.map(|info| {names.snake(record)}_json(&info))"
    else:
        expr = f"{call}.map(Value::from)"
    if not body:
        return [f'        "{f.op}" => {expr},']
    return [f'        "{f.op}" => {{', *["            " + b for b in body], f"            {expr}", "        }"]


def domain_lines(d: Domain) -> list[str]:
    """Return the call fn of one domain: one arm per function."""
    m = names.snake(d.id)
    takes_options = any(f.options for f in d.functions)
    opts = "options" if takes_options else "_options"
    out = [
        f"fn call_{m}(op: &str, value: &str, {opts}: &Map<String, Value>) -> Result<Value, Error> {{",
        "    match op {",
    ]
    for f in d.functions:
        out += arm_lines(m, f)
    out += ["        _ => Err(call::unknown()),", "    }", "}", ""]
    return out


def record_lines(d: Domain) -> list[str]:
    """Return the JSON adapter of every record type that a function returns."""
    out: list[str] = []
    returned = {f.returns[len("record<") : -1] for f in d.functions if f.returns.startswith("record<")}
    for record, fields in d.types.items():
        if record not in returned:
            continue
        pairs = ", ".join(f"{rs(name)}: info.{names.snake(name)}" for name in fields)
        out += [
            f"fn {names.snake(record)}_json(info: &{names.snake(d.id)}::{record}) -> Value {{",
            f"    json!({{ {pairs} }})",
            "}",
            "",
        ]
    return out


def header_lines() -> list[str]:
    """Return the imports and the struct declarations of generated.rs."""
    return [
        f"// {HEADER}",
        "",
        "use brasil_interface::{Error, cnh, cnpj, cpf, pis, renavam, voter_id};",
        "use brasil_interface_apis::ApiError;",
        "use serde_json::{Map, Value, json};",
        "",
        "use crate::call;",
        "",
        "/// One option of a command. `json` is the spec name (C-NAME-5). `choices` is empty for a flag.",
        "pub struct OptionSpec {",
        "    pub cli: &'static str,",
        "    pub json: &'static str,",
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
        "    pub takes_value: bool,",
        "    pub summary: &'static str,",
        "    pub help: &'static str,",
        "    pub mcp_tool: &'static str,",
        "    pub options: &'static [OptionSpec],",
        "}",
        "",
        "/// An MCP tool and its description.",
        "pub struct McpTool {",
        "    pub name: &'static str,",
        "    pub description: &'static str,",
        "}",
        "",
        "/// One API operation, run as `brasili api <api> <cli_op>`.",
        "pub struct ApiOp {",
        "    pub id: &'static str,",
        "    pub api: &'static str,",
        "    pub op: &'static str,",
        "    pub cli_op: &'static str,",
        "    pub args: &'static [&'static str],",
        "    pub help: &'static str,",
        "}",
        "",
    ]


def domains_table(domains: list[Domain]) -> list[str]:
    """Return the DOMAINS table."""
    out = ["pub const DOMAINS: &[DomainSpec] = &["]
    for d in domains:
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
    for f, cli_domain, cli_op, prov in rows:
        out += command_lines(f, cli_domain, cli_op, prov)
    return [*out, "];", ""]


def mcp_tool_lines(tool: str, rows: list[Row], api_ops: list[CatalogFunction]) -> list[str]:
    """Return the McpTool literal of one tool: its intro, then one line per function it groups."""
    lines = [MCP_INTRO[tool], "", "Operations:" if tool == "api_call" else "Functions:"]
    if tool == "api_call":
        lines += [f"- {op['id']}: {API_HELP[op['id']]} Provenance: {op['provenance']}." for op in api_ops]
    else:
        lines += [
            f"- {f.domain}: {f.summary['en']} Provenance: {prov}." for f, _, _, prov in rows if f.mcp_tool == tool
        ]
    description = "\n".join(lines)
    return ["    McpTool {", f"        name: {rs(tool)},", f"        description: {rs(description)},", "    },"]


def mcp_tools_table(rows: list[Row], api_ops: list[CatalogFunction]) -> list[str]:
    """Return the MCP_TOOLS table."""
    out = ["pub const MCP_TOOLS: &[McpTool] = &["]
    for tool in [*GROUPED_TOOLS, "api_call"]:
        out += mcp_tool_lines(tool, rows, api_ops)
    return [*out, "];", ""]


def api_ops_table(api_ops: list[CatalogFunction]) -> list[str]:
    """Return the API_OPS table."""
    out = ["pub const API_OPS: &[ApiOp] = &["]
    for op in api_ops:
        api, name = op["id"].split(".", 1)
        args = ", ".join(rs(a) for a in API_ARGS.get(op["id"], []))
        out += [
            "    ApiOp {",
            f"        id: {rs(op['id'])},",
            f"        api: {rs(api)},",
            f"        op: {rs(name)},",
            f"        cli_op: {rs(names.kebab(name))},",
            f"        args: &[{args}],",
            f"        help: {rs(API_HELP[op['id']])},",
            "    },",
        ]
    return [*out, "];", ""]


def call_lines(domains: list[Domain]) -> list[str]:
    """Return the `call` dispatch, which picks the domain fn for a spec function id."""
    out = [
        "/// Runs one spec function. `value` is ignored by `generate`. The caller checks the option names.",
        "pub fn call(id: &str, value: &str, options: &Map<String, Value>) -> Result<Value, Error> {",
        "    let (domain, op) = id.split_once('.').unwrap_or((id, \"\"));",
        "    match domain {",
    ]
    out.extend(f'        "{d.id}" => call_{names.snake(d.id)}(op, value, options),' for d in domains)
    return [*out, "        _ => Err(call::unknown()),", "    }", "}", ""]


def api_arm_lines(op: CatalogFunction) -> list[str]:
    """Return the arm of `call_api` for one API op: it reads its arguments, then calls the client."""
    method = API_METHODS[op["id"]]
    needs = API_ARGS.get(op["id"], [])
    out = [f'        "{op["id"]}" => {{', "            let client = call::ibge_client(base_url);"]
    out += [f'            let {a} = call::api_arg("{op["id"]}", args, "{a}")?;' for a in needs]
    out.append(f"            Ok(call::to_json(client.{method}({', '.join(needs)})?))")
    return [*out, "        }"]


def call_api_lines(api_ops: list[CatalogFunction]) -> list[str]:
    """Return the `call_api` dispatch over the API ops."""
    out = [
        "/// Runs one API operation. `base_url` replaces the public host when given.",
        "pub fn call_api(",
        "    id: &str,",
        "    base_url: Option<&str>,",
        "    args: &Map<String, Value>,",
        ") -> Result<Value, ApiError> {",
        "    match id {",
    ]
    for op in api_ops:
        out.extend(api_arm_lines(op))
    return [*out, "        _ => Err(call::unknown_api()),", "    }", "}", ""]


def render(domains: list[Domain]) -> dict[str, str]:
    """Render generated.rs: the spec tables, the dispatch and the API dispatch."""
    catalog = cast("Catalog", json.loads((ROOT / "spec/catalog/catalog.json").read_text()))
    cat_by_id = {f["id"]: f for f in catalog["functions"]}
    sources = cast("dict[str, list[dict[str, str]]]", json.loads((ROOT / "spec/catalog/sources.json").read_text()))
    titles = {s["id"]: s["title"] for s in sources["sources"]}
    api_ops = [
        f for f in catalog["functions"] if f["kind"] == "network" and f["status"] == "ship" and f["id"] in API_METHODS
    ]

    rows: list[Row] = [
        (f, names.kebab(d.id), names.kebab(f.op), provenance(cat_by_id[f.id], titles))
        for d in domains
        for f in d.functions
    ]
    out = header_lines()
    out += domains_table(domains)
    out += commands_table(rows)
    out += mcp_tools_table(rows, api_ops)
    out += api_ops_table(api_ops)
    out += call_lines(domains)
    for d in domains:
        out += domain_lines(d)
    for d in domains:
        out += record_lines(d)
    out += call_api_lines(api_ops)
    return {OUT: "\n".join(out)}
