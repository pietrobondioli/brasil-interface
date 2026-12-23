"""MCP side of the Rust CLI backend, and the struct declarations of its index.

The tool intros and annotations, the JSON schemas of each function's input and output, the Rust that
assembles the tools from their members at first use, and the structs every area's tables fill.
"""

from tools.codegen import names
from tools.codegen.model import Domain, Function, Option, inner, record_name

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


def json_schema(t: str, d: Domain, *, is_output: bool) -> dict[str, object]:
    """Return the JSON Schema Draft 2020-12 object for a contract type."""
    if t in JSON_TYPES:
        return {"type": JSON_TYPES[t]}
    item = inner(t, "list")
    if item is not None:
        return {"type": "array", "items": json_schema(item, d, is_output=is_output)}
    item = inner(t, "optional")
    if item is not None:
        sub = json_schema(item, d, is_output=is_output)
        return {**sub, "type": [sub["type"], "null"]}
    name = record_name(t)
    fields = d.types[name or t]
    # Returned records always emit every field (as null when None); input records allow omitting optionals.
    required = list(fields) if is_output else [k for k, v in fields.items() if inner(v, "optional") is None]
    return {
        "type": "object",
        "properties": {k: json_schema(v, d, is_output=is_output) for k, v in fields.items()},
        "required": required,
        "additionalProperties": False,
    }


def option_json_schema(o: Option, d: Domain) -> dict[str, object]:
    """Return the JSON Schema for one option."""
    if o.enum_values:
        return {"type": "string", "enum": o.enum_values}
    return json_schema(o.type, d, is_output=False)


def mcp_input_variant(d: Domain, f: Function) -> dict[str, object]:
    """Return the discriminated input schema branch for one (domain, op)."""
    if f.params:
        args_schema: dict[str, object] = {
            "type": "array",
            "prefixItems": [json_schema(p["type"], d, is_output=False) for p in f.params],
            "items": False,
            "minItems": len(f.params),
            "maxItems": len(f.params),
        }
    else:
        args_schema = {"type": "array", "maxItems": 0}
    options = {names.camel(o.name): option_json_schema(o, d) for o in f.options if o.name != STRIPPED_MCP_OPTION}
    return {
        "type": "object",
        "properties": {
            "domain": {"type": "string", "const": f.domain},
            "op": {"type": "string", "const": f.op},
            "args": args_schema,
            "options": {"type": "object", "properties": options, "additionalProperties": False},
        },
        "required": ["domain", "op", "args"],
        "additionalProperties": False,
    }


MCP_ASSEMBLY = r"""/// Every MCP tool, assembled on first use from its header and the members that name it, in area
/// order. `explain` is no spec function, so its members are written by hand.
pub static MCP_TOOLS: LazyLock<Vec<McpTool>> =
    LazyLock::new(|| MCP_HEADERS.iter().map(mcp_tool).collect());

/// One tool: its description lists its functions, and its schemas are those of its members.
fn mcp_tool(header: &McpHeader) -> McpTool {
    let members: Vec<&McpMember> = MCP_MEMBERS
        .iter()
        .copied()
        .flatten()
        .chain(explain::MCP_MEMBERS)
        .filter(|m| m.tool == header.name)
        .collect();
    let mut description = format!("{}\n\nFunctions:", header.intro);
    for m in &members {
        description.push('\n');
        description.push_str(m.line);
    }
    let mut outputs: Vec<&McpMember> = Vec::new();
    for m in &members {
        if !outputs.iter().any(|o| o.output == m.output) {
            outputs.push(m);
        }
    }
    let inputs: Vec<&str> = members.iter().map(|m| m.input).collect();
    let schemas: Vec<&str> = outputs.iter().map(|m| m.output).collect();
    let output_schema = match outputs.as_slice() {
        [only] => only.output.to_string(),
        many if many.iter().all(|m| m.object) => {
            format!(r#"{{"type":"object","oneOf":[{}]}}"#, schemas.join(","))
        }
        _ => format!(r#"{{"oneOf":[{}]}}"#, schemas.join(",")),
    };
    McpTool {
        name: header.name,
        description,
        idempotent: header.idempotent,
        open_world: header.open_world,
        input_schema: format!(r#"{{"type":"object","oneOf":[{}]}}"#, inputs.join(",")),
        output_schema,
    }
}
"""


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
