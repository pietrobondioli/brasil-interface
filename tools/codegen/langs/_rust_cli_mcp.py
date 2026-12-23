"""MCP tools of the Rust CLI backend: each grouped tool's intro, annotations and JSON schemas.

rust_cli.py writes them into packages/rust/cli/src/generated.rs. _docs_cli_mcp.py reads the intro
and the annotations.
"""

import json

from tools.codegen import names
from tools.codegen.langs import rust
from tools.codegen.model import Domain, Function, Option, inner, record_name

# Intro of each grouped MCP tool. The function lines are added from the spec.
MCP_INTRO = {
    "validate": "Checks whether a Brazilian document number is valid, check digits included, or whether a date is "
    "a holiday. A bad value gives false, not an error.",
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


# (spec domain, spec function, CLI domain, CLI op, provenance text)
Row = tuple[Domain, Function, str, str, str]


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


def mcp_output_schema(members: list[tuple[Domain, Function, str]]) -> dict[str, object]:
    """Return the outputSchema for one MCP tool."""
    schemas: list[dict[str, object]] = []
    for d, f, _ in members:
        candidate = json_schema(f.returns, d, is_output=True)
        if candidate not in schemas:
            schemas.append(candidate)
    if len(schemas) == 1:
        return schemas[0]
    if all(s.get("type") == "object" for s in schemas):
        return {"type": "object", "oneOf": schemas}
    return {"oneOf": schemas}


def compact_json(value: dict[str, object]) -> str:
    """Serialize a JSON schema compactly as a Rust string literal."""
    return rust.rs_value(json.dumps(value, ensure_ascii=False, separators=(",", ":")))


def mcp_tool_lines(tool: str, rows: list[Row]) -> list[str]:
    """Return the McpTool literal of one tool: its intro, functions, annotations and schemas."""
    members = [(d, f, prov) for d, f, _, _, prov in rows if f.mcp_tool == tool]
    lines = [MCP_INTRO[tool], "", "Functions:"]
    for _, f, prov in members:
        args = ", ".join(p["name"] for p in f.params)
        lines.append(f"- {f.id}({args}): {f.summary['en']} Provenance: {prov}.")
    description = "\n".join(lines)
    idempotent, open_world = MCP_ANNOTATIONS[tool]
    input_schema: dict[str, object] = {"type": "object", "oneOf": [mcp_input_variant(d, f) for d, f, _ in members]}
    output_schema = mcp_output_schema(members)
    return [
        "    McpTool {",
        f"        name: {rust.rs_value(tool)},",
        f"        description: {rust.rs_value(description)},",
        f"        idempotent: {str(idempotent).lower()},",
        f"        open_world: {str(open_world).lower()},",
        f"        input_schema: {compact_json(input_schema)},",
        f"        output_schema: {compact_json(output_schema)},",
        "    },",
    ]


def mcp_tools_table(rows: list[Row]) -> list[str]:
    """Return the MCP_TOOLS table."""
    out = ["pub const MCP_TOOLS: &[McpTool] = &["]
    for tool in MCP_INTRO:
        out += mcp_tool_lines(tool, rows)
    return [*out, "];", ""]
