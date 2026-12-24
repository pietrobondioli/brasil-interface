//! MCP server over stdio, on the official SDK (`rmcp`). Tools come from the generated table.
//! Tool results carry `structuredContent` alongside the JSON text fallback; a library error is an
//! `isError` result with `{"error": {kind, function, message, rule}}`.

use std::error::Error as StdError;
use std::future::Future;
use std::sync::Arc;

use rmcp::model::{
    CallToolRequestParams, CallToolResponse, CallToolResult, Implementation, ListToolsResult,
    PaginatedRequestParams, ServerCapabilities, ServerConfig, Tool, ToolAnnotations,
};
use rmcp::service::RequestContext;
use rmcp::{ErrorData, RoleServer, ServerHandler, ServiceExt};
use serde_json::{Map, Value};

use crate::call::{self, Failure, Request};
use crate::explain;
use crate::generated::{COMMANDS, MCP_TOOLS, McpTool};

const API_TOOL: &str = "api_call";
/// The tool that also has the op `explain`, which is no spec function (DEC-360).
const INSPECT_TOOL: &str = "inspect";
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
            .map(tool_of)
            .collect::<Result<Vec<Tool>, ErrorData>>()
            .map(ListToolsResult::with_all_items);
        std::future::ready(tools)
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

/// Structured JSON plus a text JSON fallback; on failure an `isError` result with
/// `{"error": {kind, function, message, rule}}`. `rmcp` strips non-object `structuredContent` and
/// `outputSchema` for peers older than `2026-07-28` while preserving the text fallback.
fn to_result(outcome: Result<Value, Failure>) -> CallToolResult {
    match outcome {
        Ok(value) => CallToolResult::structured(value),
        Err(failure) => CallToolResult::structured_error(failure.to_json()),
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
        .copied()
        .flatten()
        .find(|c| c.mcp_tool == tool && c.domain == domain && c.op == op);
    let id = match command {
        Some(command) => command.id,
        None if tool == INSPECT_TOOL && op == explain::OP => explain::OP,
        None => {
            let message = format!("no function {domain}.{op} for this tool");
            return Err(Failure::request(tool, message));
        }
    };
    let args = arguments.get("args").and_then(Value::as_array);
    let args = args.ok_or_else(|| Failure::request(id, "args must be an array"))?;
    let empty = Map::new();
    // A null options value is not given (DEC-334), as a null option value is.
    let options = arguments
        .get("options")
        .filter(|value| !value.is_null())
        .map_or(Some(&empty), Value::as_object);
    let options = options.ok_or_else(|| Failure::request(id, "options must be an object"))?;
    if options.contains_key(BASE_URL) {
        let message = "baseUrl cannot be set from an MCP client";
        return Err(Failure::request(id, message));
    }
    if id == explain::OP {
        return explain::call(domain, args, options);
    }
    call::run(&Request { id, args, options })
}

/// The MCP tool of a generated tool. A schema that is not JSON fails the list, not an empty schema.
fn tool_of(tool: &McpTool) -> Result<Tool, ErrorData> {
    Ok(Tool::new(
        tool.name,
        tool.description.clone(),
        parse_schema(&tool.input_schema)?,
    )
    .with_raw_output_schema(parse_schema(&tool.output_schema)?)
    .with_annotations(
        ToolAnnotations::new()
            .read_only(true)
            .destructive(false)
            .idempotent(tool.idempotent)
            .open_world(tool.open_world),
    ))
}

fn parse_schema(raw: &str) -> Result<Arc<Map<String, Value>>, ErrorData> {
    serde_json::from_str(raw).map(Arc::new).map_err(|error| {
        ErrorData::internal_error(format!("tool schema is not JSON: {error}"), None)
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn tool(input_schema: &str, output_schema: &str) -> McpTool {
        McpTool {
            name: "test",
            description: String::new(),
            idempotent: true,
            open_world: false,
            input_schema: input_schema.to_owned(),
            output_schema: output_schema.to_owned(),
        }
    }

    #[test]
    fn a_schema_that_is_not_json_fails_the_tool_not_an_empty_schema() {
        assert!(tool_of(&tool("{", "{}")).is_err());
        assert!(tool_of(&tool("{}", "{")).is_err());
        assert!(tool_of(&tool("{}", "{}")).is_ok());
    }
}
