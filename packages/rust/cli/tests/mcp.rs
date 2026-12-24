//! Drives `brasili mcp` over stdio with JSON-RPC lines.

use std::error::Error;
use std::io::{BufRead, BufReader, Write};
use std::process::{Child, ChildStdout, Command, Stdio};

use serde_json::{Map, Value, json};

type TestResult = Result<(), Box<dyn Error>>;

struct Session {
    child: Child,
    stdout: BufReader<ChildStdout>,
    next_id: u64,
    inline_meta: bool,
}

impl Session {
    /// `brasili mcp` with the given flags, initialised on `2025-06-18` (legacy handshake).
    fn start(flags: &[&str]) -> Result<Self, Box<dyn Error>> {
        let mut session = Self::spawn(flags, false)?;
        let init = session.request(
            "initialize",
            &json!({
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": { "name": "test", "version": "0" }
            }),
        )?;
        assert!(init.pointer("/capabilities/tools").is_some(), "{init}");
        session.send(&json!({ "jsonrpc": "2.0", "method": "notifications/initialized" }))?;
        Ok(session)
    }

    /// `brasili mcp` speaking protocol `2026-07-28` (inline lifecycle, keeps non-object outputs).
    fn start_latest(flags: &[&str]) -> Result<Self, Box<dyn Error>> {
        Self::spawn(flags, true)
    }

    fn spawn(flags: &[&str], inline_meta: bool) -> Result<Self, Box<dyn Error>> {
        let mut child = Command::new(env!("CARGO_BIN_EXE_brasili"))
            .arg("mcp")
            .args(flags)
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .spawn()?;
        let stdout = BufReader::new(child.stdout.take().ok_or("stdout")?);
        Ok(Self {
            child,
            stdout,
            next_id: 1,
            inline_meta,
        })
    }

    fn send(&mut self, message: &Value) -> Result<(), Box<dyn Error>> {
        let stdin = self.child.stdin.as_mut().ok_or("stdin closed")?;
        writeln!(stdin, "{message}")?;
        stdin.flush()?;
        Ok(())
    }

    /// Sends a request and returns its result.
    fn request(&mut self, method: &str, params: &Value) -> Result<Value, Box<dyn Error>> {
        let id = self.next_id;
        self.next_id += 1;
        let mut params = params.clone();
        if self.inline_meta
            && let Some(obj) = params.as_object_mut()
        {
            obj.insert(
                "_meta".to_owned(),
                json!({
                    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
                    "io.modelcontextprotocol/clientCapabilities": {},
                }),
            );
        }
        self.send(&json!({ "jsonrpc": "2.0", "id": id, "method": method, "params": params }))?;
        loop {
            let mut line = String::new();
            if self.stdout.read_line(&mut line)? == 0 {
                return Err("server closed".into());
            }
            let message: Value = serde_json::from_str(&line)?;
            if message.get("id") == Some(&json!(id)) {
                assert!(message.get("error").is_none(), "{message}");
                return Ok(message.get("result").cloned().unwrap_or_default());
            }
        }
    }

    fn call(&mut self, name: &str, arguments: &Value) -> Result<Value, Box<dyn Error>> {
        self.request(
            "tools/call",
            &json!({ "name": name, "arguments": arguments }),
        )
    }

    /// The tools the server lists, by name.
    fn tools(&mut self) -> Result<Map<String, Value>, Box<dyn Error>> {
        let listed = self.request("tools/list", &json!({}))?;
        let tools = listed.get("tools").and_then(Value::as_array);
        let tools = tools.ok_or("tools")?;
        let named = tools
            .iter()
            .filter_map(|t| Some((t.get("name")?.as_str()?.to_owned(), t.clone())));
        Ok(named.collect())
    }

    /// The JSON text of a call that works, plus `structuredContent` when present.
    fn value(&mut self, name: &str, arguments: &Value) -> Result<Value, Box<dyn Error>> {
        let result = self.call(name, arguments)?;
        assert_eq!(result.get("isError"), Some(&json!(false)), "{result}");
        let text = text_of(&result)?;
        if let Some(structured) = result.get("structuredContent") {
            assert_eq!(structured, &text, "{result}");
        }
        Ok(text)
    }

    /// The error of a call that does not, always carrying both text and `structuredContent`.
    fn error(&mut self, name: &str, arguments: &Value) -> Result<Value, Box<dyn Error>> {
        let result = self.call(name, arguments)?;
        assert_eq!(result.get("isError"), Some(&json!(true)), "{result}");
        let text = text_of(&result)?;
        assert_eq!(result.get("structuredContent"), Some(&text), "{result}");
        Ok(text.get("error").cloned().ok_or("error")?)
    }
}

impl Drop for Session {
    /// Closing stdin ends the server cleanly, so its coverage is written.
    fn drop(&mut self) {
        drop(self.child.stdin.take());
        let _ = self.child.wait();
    }
}

/// The text of a tool result, parsed as JSON.
fn text_of(result: &Value) -> Result<Value, Box<dyn Error>> {
    let text = result.pointer("/content/0/text").and_then(Value::as_str);
    Ok(serde_json::from_str(text.ok_or("text")?)?)
}

#[test]
fn offers_one_tool_per_kind_and_the_network_only_when_allowed() -> TestResult {
    let mut names = vec![
        "build", "convert", "format", "generate", "inspect", "lookup", "parse", "validate",
    ];
    let mut listed: Vec<String> = Session::start(&[])?
        .tools()?
        .into_iter()
        .map(|t| t.0)
        .collect();
    listed.sort();
    assert_eq!(listed, names);

    names.insert(0, "api_call");
    let tools = Session::start(&["--allow-network"])?.tools()?;
    let mut listed: Vec<&String> = tools.keys().collect();
    listed.sort();
    assert_eq!(listed, names);

    // Every tool carries annotations; only generate is non-idempotent and only api_call is open-world.
    for (name, tool) in &tools {
        let want = json!({
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": name != "generate",
            "openWorldHint": name == "api_call",
        });
        assert_eq!(tool.get("annotations"), Some(&want), "{name}");
        assert_eq!(tool["inputSchema"]["type"], "object", "{name}");
        assert!(tool["inputSchema"].get("properties").is_none(), "{name}");
        assert!(tool["inputSchema"]["oneOf"].is_array(), "{name}");
    }

    // Legacy 2025-06-18 keeps object outputSchema (inspect) and strips non-object schemas.
    assert_eq!(tools["inspect"]["outputSchema"]["type"], "object");
    assert!(tools["inspect"]["outputSchema"]["oneOf"].is_array());
    for scalar in [
        "validate", "format", "parse", "generate", "convert", "build",
    ] {
        assert!(tools[scalar].get("outputSchema").is_none(), "{scalar}");
    }

    let api_variants = tools["api_call"]["inputSchema"]["oneOf"]
        .as_array()
        .ok_or("api_call oneOf")?;
    for variant in api_variants {
        let options = &variant["properties"]["options"]["properties"];
        assert_eq!(options["timeout"], json!({ "type": "integer" }));
        assert_eq!(options["userAgent"], json!({ "type": "string" }));
        assert!(options.get("baseUrl").is_none(), "{variant}");
    }
    let build_variant = &tools["build"]["inputSchema"]["oneOf"][0];
    assert_eq!(build_variant["properties"]["domain"]["const"], "pixCode");
    assert_eq!(build_variant["properties"]["op"]["const"], "build");
    let pix_input = &build_variant["properties"]["args"]["prefixItems"][0];
    assert_eq!(pix_input["type"], "object");
    assert_eq!(pix_input["additionalProperties"], false);
    assert_eq!(
        pix_input["required"],
        json!(["pixKey", "merchantName", "merchantCity"])
    );
    let gen_variants = tools["generate"]["inputSchema"]["oneOf"]
        .as_array()
        .ok_or("generate oneOf")?;
    for variant in gen_variants {
        assert_eq!(variant["properties"]["args"]["maxItems"], 0, "{variant}");
    }
    let validate_variants = tools["validate"]["inputSchema"]["oneOf"]
        .as_array()
        .ok_or("validate oneOf")?;
    let ie_valid = validate_variants
        .iter()
        .find(|v| v["properties"]["domain"]["const"] == "ie")
        .ok_or("ie.isValid")?;
    assert_eq!(ie_valid["properties"]["args"]["minItems"], 2);
    assert_eq!(ie_valid["properties"]["args"]["maxItems"], 2);
    assert_eq!(
        ie_valid["properties"]["options"]["properties"]["mode"],
        json!({ "type": "string", "enum": ["permissive", "strict"] })
    );
    Ok(())
}

#[test]
fn latest_protocol_exposes_output_schemas_and_structured_content() -> TestResult {
    let mut session = Session::start_latest(&["--allow-network"])?;
    let tools = session.tools()?;
    assert_eq!(
        tools["validate"]["outputSchema"],
        json!({ "type": "boolean" })
    );
    assert_eq!(tools["format"]["outputSchema"], json!({ "type": "string" }));
    assert_eq!(tools["inspect"]["outputSchema"]["type"], "object");
    // Lookups answer with strings, lists and records alike, so the schema is a oneOf with no type.
    assert!(tools["lookup"]["outputSchema"]["oneOf"].is_array());
    assert!(tools["lookup"]["outputSchema"].get("type").is_none());
    assert!(tools["api_call"]["outputSchema"]["oneOf"].is_array());

    let result = session.call(
        "validate",
        &json!({ "domain": "cpf", "op": "isValid", "args": ["529.982.247-25"] }),
    )?;
    assert_eq!(result.get("isError"), Some(&json!(false)), "{result}");
    assert_eq!(
        result.get("structuredContent"),
        Some(&json!(true)),
        "{result}"
    );
    assert_eq!(text_of(&result)?, json!(true));
    Ok(())
}

#[test]
fn calls_reach_the_library() -> TestResult {
    let mut session = Session::start(&[])?;
    for (tool, arguments, want) in [
        (
            "validate",
            json!({ "domain": "cpf", "op": "isValid", "args": ["529.982.247-25"] }),
            json!(true),
        ),
        (
            "validate",
            json!({ "domain": "date", "op": "isHoliday", "args": ["2024-07-09"], "options": { "uf": "SP" } }),
            json!(true),
        ),
        (
            "lookup",
            json!({ "domain": "municipality", "op": "getCodeByName", "args": ["São Paulo", "SP"] }),
            json!("3550308"),
        ),
    ] {
        assert_eq!(session.value(tool, &arguments)?, want, "{arguments}");
    }
    let input =
        json!({ "pixKey": "+5561912345678", "merchantName": "Ana", "merchantCity": "Brasilia" });
    let code = session.value(
        "build",
        &json!({ "domain": "pixCode", "op": "build", "args": [input] }),
    )?;
    let info_call = session.call(
        "inspect",
        &json!({ "domain": "pixCode", "op": "getInfo", "args": [code] }),
    )?;
    assert_eq!(info_call.get("isError"), Some(&json!(false)), "{info_call}");
    let info = text_of(&info_call)?;
    assert_eq!(
        info_call.get("structuredContent"),
        Some(&info),
        "{info_call}"
    );
    assert_eq!(info["merchantName"], "Ana");
    let error = session.error(
        "format",
        &json!({ "domain": "cpf", "op": "format", "args": ["123"] }),
    )?;
    assert_eq!(error["kind"], "invalid_input");
    Ok(())
}

#[test]
fn bad_calls_are_invalid_argument() -> TestResult {
    let mut session = Session::start(&["--allow-network"])?;
    for (tool, arguments) in [
        (
            "validate",
            json!({ "domain": "nope", "op": "x", "args": [] }),
        ),
        // The explain op is only reachable through inspect.
        (
            "validate",
            json!({ "domain": "cpf", "op": "explain", "args": ["x"] }),
        ),
        // An op of another kind is not in this tool.
        (
            "format",
            json!({ "domain": "cpf", "op": "isValid", "args": ["x"] }),
        ),
        (
            "validate",
            json!({ "domain": "cpf", "op": "isValid", "args": "x" }),
        ),
        (
            "validate",
            json!({ "domain": "cpf", "op": "isValid", "args": [] }),
        ),
        (
            "validate",
            json!({ "domain": "cpf", "op": "isValid", "args": ["x"], "options": "x" }),
        ),
        (
            "validate",
            json!({ "domain": "cpf", "op": "isValid", "args": ["x"], "options": { "bogus": true } }),
        ),
        (
            "api_call",
            json!({ "domain": "ibge", "op": "listMunicipalities", "args": ["XX"] }),
        ),
        // A tool call must not choose the host.
        (
            "api_call",
            json!({ "domain": "ibge", "op": "listStates", "args": [], "options": { "baseUrl": "http://127.0.0.1:9" } }),
        ),
    ] {
        let error = session.error(tool, &arguments)?;
        assert_eq!(error["kind"], "invalid_argument", "{arguments}");
    }
    Ok(())
}

#[test]
fn the_cep_email_and_plate_functions_reach_the_library() -> TestResult {
    let mut session = Session::start(&[])?;
    for (tool, arguments, want) in [
        (
            "validate",
            json!({ "domain": "cep", "op": "isValid", "args": ["01311-000"] }),
            json!(true),
        ),
        (
            "validate",
            json!({ "domain": "email", "op": "isValid", "args": ["pietro@example.com"] }),
            json!(true),
        ),
        (
            "format",
            json!({ "domain": "cep", "op": "format", "args": ["01310100"] }),
            json!("01310-100"),
        ),
        (
            "inspect",
            json!({ "domain": "licensePlate", "op": "getFormat", "args": ["ABC1234"] }),
            json!({ "format": "legacy" }),
        ),
        (
            "convert",
            json!({ "domain": "licensePlate", "op": "convertToMercosul", "args": ["ABC1234"] }),
            json!("ABC1C34"),
        ),
    ] {
        assert_eq!(session.value(tool, &arguments)?, want, "{arguments}");
    }
    let plate = session.value(
        "generate",
        &json!({ "domain": "licensePlate", "op": "generate", "args": [], "options": { "plateFormat": "legacy", "formatted": true } }),
    )?;
    assert_eq!(plate.as_str().map(str::len), Some(8), "{plate}");
    for (tool, arguments, kind) in [
        (
            "format",
            json!({ "domain": "cep", "op": "format", "args": ["1310100"] }),
            "invalid_input",
        ),
        (
            "generate",
            json!({ "domain": "licensePlate", "op": "generate", "args": [], "options": { "plateFormat": "mercosu" } }),
            "invalid_argument",
        ),
    ] {
        assert_eq!(
            session.error(tool, &arguments)?["kind"],
            kind,
            "{arguments}"
        );
    }
    Ok(())
}

#[test]
fn the_caepf_cei_cno_and_rg_functions_reach_the_library() -> TestResult {
    let mut session = Session::start(&[])?;
    for (tool, arguments, want) in [
        (
            "validate",
            json!({ "domain": "caepf", "op": "isValid", "args": ["12345678900100"] }),
            json!(true),
        ),
        (
            "validate",
            json!({ "domain": "cei", "op": "isValid", "args": ["212345678916"] }),
            json!(true),
        ),
        (
            "format",
            json!({ "domain": "cno", "op": "format", "args": ["212345678916"] }),
            json!("21.234.56789/16"),
        ),
        (
            "validate",
            json!({ "domain": "rg", "op": "isValid", "args": ["24.598.981-1", "SP"], "options": { "checkDigit": true } }),
            json!(false),
        ),
        (
            "format",
            json!({ "domain": "rg", "op": "format", "args": ["27998111", "MG"] }),
            json!("M27998111"),
        ),
    ] {
        assert_eq!(session.value(tool, &arguments)?, want, "{arguments}");
    }
    for (tool, arguments, kind) in [
        (
            "format",
            json!({ "domain": "caepf", "op": "format", "args": ["123"] }),
            "invalid_input",
        ),
        (
            "validate",
            json!({ "domain": "rg", "op": "isValid", "args": ["1234567890", "RS"], "options": { "checkDigit": true } }),
            "unsupported",
        ),
        (
            "format",
            json!({ "domain": "rg", "op": "format", "args": ["12030001", "XX"] }),
            "invalid_argument",
        ),
    ] {
        assert_eq!(
            session.error(tool, &arguments)?["kind"],
            kind,
            "{arguments}"
        );
    }
    Ok(())
}

#[test]
fn api_call_is_refused_without_the_flag() -> TestResult {
    let error = Session::start(&[])?.error(
        "api_call",
        &json!({ "domain": "ibge", "op": "listStates", "args": [] }),
    )?;
    assert_eq!(error["kind"], "invalid_argument");
    Ok(())
}

#[test]
fn a_server_that_loses_its_client_at_start_exits_1() -> TestResult {
    let mut child = Command::new(env!("CARGO_BIN_EXE_brasili"))
        .arg("mcp")
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()?;
    let status = child.wait()?;
    assert_eq!(status.code(), Some(1));
    Ok(())
}
