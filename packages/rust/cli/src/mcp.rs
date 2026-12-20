//! MCP server over stdio, on the official SDK (`rmcp`). Tools come from the generated table.
//! Tool results are JSON text; a library error is an `isError` result with the spec kind.

use std::collections::BTreeSet;
use std::error::Error as StdError;
use std::future::Future;
use std::sync::Arc;

use brasil_interface::Error;
use brasil_interface_apis::ApiError;
use rmcp::model::{
    CallToolRequestParams, CallToolResponse, CallToolResult, ContentBlock, Implementation,
    ListToolsResult, PaginatedRequestParams, ServerCapabilities, ServerConfig, Tool,
};
use rmcp::service::RequestContext;
use rmcp::{ErrorData, RoleServer, ServerHandler, ServiceExt};
use serde_json::{Map, Value, json};

use crate::call;
use crate::generated::{API_OPS, COMMANDS, MCP_TOOLS};

const API_TOOL: &str = "api_call";

#[derive(Clone)]
struct Brasili {
    allow_network: bool,
}

/// Serves MCP on stdin and stdout until the client closes the connection.
pub async fn serve(allow_network: bool) -> Result<(), Box<dyn StdError>> {
    let running = Brasili { allow_network }
        .serve(rmcp::transport::stdio())
        .await?;
    running.waiting().await?;
    Ok(())
}

impl ServerHandler for Brasili {
    fn get_info(&self) -> ServerConfig {
        ServerConfig::new(ServerCapabilities::builder().enable_tools().build())
            .with_server_info(Implementation::new("brasili", env!("CARGO_PKG_VERSION")))
            .with_instructions(
                "Brazilian document checks. Pick a domain and an op (for example voterId and isValid) \
                 and pass the value in args. generate returns test data only.",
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
            .map(|tool| {
                let schema = if tool.name == API_TOOL {
                    api_schema()
                } else {
                    grouped_schema(tool.name)
                };
                Tool::new(tool.name, tool.description, schema)
            })
            .collect();
        std::future::ready(Ok(ListToolsResult::with_all_items(tools)))
    }

    async fn call_tool(
        &self,
        request: CallToolRequestParams,
        _context: RequestContext<RoleServer>,
    ) -> Result<CallToolResponse, ErrorData> {
        let name = request.name.to_string();
        let arguments = request.arguments.unwrap_or_default();
        let allow_network = self.allow_network;
        // The library and the API client block, so they run off the async runtime.
        let outcome =
            tokio::task::spawn_blocking(move || run_tool(&name, &arguments, allow_network))
                .await
                .unwrap_or_else(|error| {
                    Err(Failure::new("internal", "brasili", error.to_string()))
                });
        Ok(to_result(outcome).into())
    }
}

/// A failed tool call: the spec kind, the function and the message.
struct Failure {
    kind: String,
    function: String,
    message: String,
}

impl Failure {
    fn new(kind: &str, function: &str, message: impl Into<String>) -> Self {
        Self {
            kind: kind.to_owned(),
            function: function.to_owned(),
            message: message.into(),
        }
    }
}

impl From<Error> for Failure {
    fn from(error: Error) -> Self {
        Self::new(error.kind(), error.function(), error.message())
    }
}

impl From<ApiError> for Failure {
    fn from(error: ApiError) -> Self {
        Self::new(error.kind.as_str(), error.function, error.message)
    }
}

/// JSON text on success; on failure an `isError` result with `{"error": {kind, function, message}}`.
fn to_result(outcome: Result<Value, Failure>) -> CallToolResult {
    match outcome {
        Ok(value) => CallToolResult::success(vec![ContentBlock::text(value.to_string())]),
        Err(failure) => CallToolResult::error(vec![ContentBlock::text(
            json!({
                "error": {
                    "kind": failure.kind,
                    "function": failure.function,
                    "message": failure.message,
                }
            })
            .to_string(),
        )]),
    }
}

fn run_tool(
    tool: &str,
    arguments: &Map<String, Value>,
    allow_network: bool,
) -> Result<Value, Failure> {
    if tool == API_TOOL {
        return if allow_network {
            run_api(arguments)
        } else {
            Err(Failure::new(
                "invalid_argument",
                tool,
                "api_call needs brasili mcp --allow-network",
            ))
        };
    }
    let domain = arguments
        .get("domain")
        .and_then(Value::as_str)
        .unwrap_or_default();
    let op = arguments
        .get("op")
        .and_then(Value::as_str)
        .unwrap_or_default();
    let Some(command) = COMMANDS
        .iter()
        .find(|c| c.mcp_tool == tool && c.domain == domain && c.op == op)
    else {
        return Err(Failure::new(
            "invalid_argument",
            tool,
            format!("no function {domain}.{op} for this tool"),
        ));
    };
    let args = match arguments.get("args") {
        Some(Value::Array(args)) => args.as_slice(),
        _ => {
            return Err(Failure::new(
                "invalid_argument",
                command.id,
                "args must be an array",
            ));
        }
    };
    let value = match (command.takes_value, args) {
        (true, [Value::String(value)]) => value.as_str(),
        (false, []) => "",
        (true, _) => {
            return Err(Failure::new(
                "invalid_argument",
                command.id,
                "args must hold one string, the value",
            ));
        }
        (false, _) => {
            return Err(Failure::new(
                "invalid_argument",
                command.id,
                "args must be empty",
            ));
        }
    };
    let empty = Map::new();
    let options = match arguments.get("options") {
        None => &empty,
        Some(Value::Object(options)) => options,
        Some(_) => {
            return Err(Failure::new(
                "invalid_argument",
                command.id,
                "options must be an object",
            ));
        }
    };
    call::invoke(command.id, value, options).map_err(Failure::from)
}

/// `api_call`: `{ api, op, args }`. Runs the IBGE client against the public host.
fn run_api(arguments: &Map<String, Value>) -> Result<Value, Failure> {
    let api = arguments
        .get("api")
        .and_then(Value::as_str)
        .unwrap_or_default();
    let op = arguments
        .get("op")
        .and_then(Value::as_str)
        .unwrap_or_default();
    let Some(spec) = API_OPS.iter().find(|o| o.api == api && o.op == op) else {
        return Err(Failure::new(
            "invalid_argument",
            API_TOOL,
            "unknown API operation",
        ));
    };
    let empty = Map::new();
    let args = match arguments.get("args") {
        None => &empty,
        Some(Value::Object(args)) => args,
        Some(_) => {
            return Err(Failure::new(
                "invalid_argument",
                spec.id,
                "args must be an object",
            ));
        }
    };
    crate::generated::call_api(spec.id, None, args).map_err(Failure::from)
}

/// Input schema of a grouped tool: a spec domain id, a spec op id, the args (one value, or none
/// for generate) and the options.
fn grouped_schema(tool: &str) -> Arc<Map<String, Value>> {
    let commands: Vec<_> = COMMANDS.iter().filter(|c| c.mcp_tool == tool).collect();
    let domains: BTreeSet<&str> = commands.iter().map(|c| c.domain).collect();
    let ops: BTreeSet<&str> = commands.iter().map(|c| c.op).collect();
    let arity = usize::from(commands.iter().any(|c| c.takes_value));
    let mut options = Map::new();
    for command in &commands {
        for option in command.options {
            let schema = if option.choices.is_empty() {
                json!({ "type": "boolean" })
            } else {
                json!({ "type": "string", "enum": option.choices })
            };
            options.entry(option.json.to_owned()).or_insert(schema);
        }
    }
    let mut properties = Map::new();
    properties.insert(
        "domain".to_owned(),
        json!({ "type": "string", "enum": domains }),
    );
    properties.insert("op".to_owned(), json!({ "type": "string", "enum": ops }));
    properties.insert(
        "args".to_owned(),
        json!({ "type": "array", "items": { "type": "string" }, "minItems": arity, "maxItems": arity }),
    );
    properties.insert(
        "options".to_owned(),
        json!({ "type": "object", "properties": options, "additionalProperties": false }),
    );
    object(json!({
        "type": "object",
        "properties": properties,
        "required": ["domain", "op", "args"],
        "additionalProperties": false,
    }))
}

/// Input schema of `api_call`: an API id, one of its operations and the string arguments.
fn api_schema() -> Arc<Map<String, Value>> {
    let mut apis: Vec<&str> = Vec::new();
    for op in API_OPS {
        if !apis.contains(&op.api) {
            apis.push(op.api);
        }
    }
    let ops: Vec<&str> = API_OPS.iter().map(|o| o.op).collect();
    object(json!({
        "type": "object",
        "properties": {
            "api": { "type": "string", "enum": apis },
            "op": { "type": "string", "enum": ops },
            "args": { "type": "object", "additionalProperties": { "type": "string" } },
        },
        "required": ["api", "op"],
        "additionalProperties": false,
    }))
}

fn object(value: Value) -> Arc<Map<String, Value>> {
    match value {
        Value::Object(map) => Arc::new(map),
        _ => Arc::new(Map::new()),
    }
}
