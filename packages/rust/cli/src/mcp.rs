//! MCP server over stdio, on the official SDK (`rmcp`). Tools come from the generated table.
//! Tool results are JSON text; a library error is an `isError` result with the spec kind.

use std::collections::BTreeSet;
use std::error::Error as StdError;
use std::future::Future;
use std::sync::Arc;

use rmcp::model::{
    CallToolRequestParams, CallToolResponse, CallToolResult, ContentBlock, Implementation,
    ListToolsResult, PaginatedRequestParams, ServerCapabilities, ServerConfig, Tool,
};
use rmcp::service::RequestContext;
use rmcp::{ErrorData, RoleServer, ServerHandler, ServiceExt};
use serde_json::{Map, Value, json};

use crate::call::{self, Failure, Request};
use crate::generated::{COMMANDS, CommandSpec, Kind, MCP_TOOLS, OptionSpec};

const API_TOOL: &str = "api_call";
/// The option `api_call` does not take: whoever writes the tool call must not choose the host
/// this machine sends requests to.
const BASE_URL: &str = "baseUrl";

#[derive(Clone)]
struct Brasili {
    allow_network: bool,
}

/// Serves MCP on stdin and stdout until the client closes the connection.
pub async fn serve(allow_network: bool) -> Result<(), Box<dyn StdError>> {
    Brasili { allow_network }
        .serve(rmcp::transport::stdio())
        .await?
        .waiting()
        .await
        .map(|_| ())
        .map_err(Box::<dyn StdError>::from)
}

impl ServerHandler for Brasili {
    fn get_info(&self) -> ServerConfig {
        ServerConfig::new(ServerCapabilities::builder().enable_tools().build())
            .with_server_info(Implementation::new("brasili", env!("CARGO_PKG_VERSION")))
            .with_instructions(
                "Brazilian documents, dates, amounts, Pix and boletos. Pick a domain and an op (for \
                 example voterId and isValid) and pass the arguments in args, in the order the tool \
                 description lists them. generate returns test data only.",
            )
    }

    fn list_tools(
        &self,
        _request: Option<PaginatedRequestParams>,
        _context: RequestContext<RoleServer>,
    ) -> impl Future<Output = Result<ListToolsResult, ErrorData>> + '_ {
        let tools = MCP_TOOLS
            .iter()
            .filter(|tool| tool.name != API_TOOL || self.allow_network)
            .map(|tool| Tool::new(tool.name, tool.description, schema(tool.name)))
            .collect();
        std::future::ready(Ok(ListToolsResult::with_all_items(tools)))
    }

    fn call_tool(
        &self,
        request: CallToolRequestParams,
        _context: RequestContext<RoleServer>,
    ) -> impl Future<Output = Result<CallToolResponse, ErrorData>> + '_ {
        let name = request.name.to_string();
        let arguments = request.arguments.unwrap_or_default();
        // The library and the API client block, so the call runs where blocking is allowed.
        let outcome =
            tokio::task::block_in_place(|| run_tool(&name, &arguments, self.allow_network));
        std::future::ready(Ok(to_result(outcome).into()))
    }
}

/// JSON text on success; on failure an `isError` result with `{"error": {kind, function, message}}`.
fn to_result(outcome: Result<Value, Failure>) -> CallToolResult {
    match outcome {
        Ok(value) => CallToolResult::success(vec![ContentBlock::text(value.to_string())]),
        Err(failure) => {
            CallToolResult::error(vec![ContentBlock::text(failure.to_json().to_string())])
        }
    }
}

fn run_tool(
    tool: &str,
    arguments: &Map<String, Value>,
    allow_network: bool,
) -> Result<Value, Failure> {
    if tool == API_TOOL && !allow_network {
        let message = "api_call needs brasili mcp --allow-network";
        return Err(Failure::request(tool, message));
    }
    let word = |key: &str| arguments.get(key).and_then(Value::as_str);
    let (domain, op) = (
        word("domain").unwrap_or_default(),
        word("op").unwrap_or_default(),
    );
    let command = COMMANDS
        .iter()
        .find(|c| c.mcp_tool == tool && c.domain == domain && c.op == op);
    let command = command.ok_or_else(|| {
        Failure::request(tool, format!("no function {domain}.{op} for this tool"))
    })?;
    let id = command.id;
    let args = arguments.get("args").and_then(Value::as_array);
    let args = args.ok_or_else(|| Failure::request(id, "args must be an array"))?;
    let empty = Map::new();
    let options = arguments
        .get("options")
        .map_or(Some(&empty), Value::as_object);
    let options = options.ok_or_else(|| Failure::request(id, "options must be an object"))?;
    if options.contains_key(BASE_URL) {
        let message = "baseUrl cannot be set from an MCP client";
        return Err(Failure::request(id, message));
    }
    call::run(&Request { id, args, options })
}

/// Input schema of a tool: a spec domain id, a spec op id, the arguments and the options.
fn schema(tool: &str) -> Arc<Map<String, Value>> {
    let commands: Vec<&CommandSpec> = COMMANDS.iter().filter(|c| c.mcp_tool == tool).collect();
    let domains: BTreeSet<&str> = commands.iter().map(|c| c.domain).collect();
    let ops: BTreeSet<&str> = commands.iter().map(|c| c.op).collect();
    let arity: BTreeSet<usize> = commands.iter().map(|c| c.params.len()).collect();
    let kinds: BTreeSet<&str> = commands
        .iter()
        .flat_map(|c| c.params)
        .map(|(_, kind)| json_type(*kind))
        .collect();
    let options: Map<String, Value> = commands
        .iter()
        .flat_map(|c| c.options)
        .filter(|option| option.json != BASE_URL)
        .map(|option| (option.json.to_owned(), option_schema(option)))
        .collect();
    // A tool whose functions take no argument has no type to list.
    let items = if kinds.is_empty() {
        json!({})
    } else {
        json!({ "type": kinds })
    };
    let schema = json!({
        "type": "object",
        "properties": {
            "domain": { "type": "string", "enum": domains },
            "op": { "type": "string", "enum": ops },
            "args": {
                "type": "array",
                "items": items,
                "minItems": arity.first(),
                "maxItems": arity.last(),
            },
            "options": {
                "type": "object",
                "properties": options,
                "additionalProperties": false,
            },
        },
        "required": ["domain", "op", "args"],
        "additionalProperties": false,
    });
    Arc::new(schema.as_object().cloned().unwrap_or_default())
}

fn option_schema(option: &OptionSpec) -> Value {
    if option.choices.is_empty() {
        json!({ "type": json_type(option.kind) })
    } else {
        json!({ "type": "string", "enum": option.choices })
    }
}

const fn json_type(kind: Kind) -> &'static str {
    match kind {
        Kind::Text => "string",
        Kind::Int => "integer",
        Kind::Record => "object",
        Kind::Flag => "boolean",
    }
}
