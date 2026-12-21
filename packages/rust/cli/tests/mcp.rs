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
}

impl Session {
    /// `brasili mcp` with the given flags, initialised and ready for calls.
    fn start(flags: &[&str]) -> Result<Self, Box<dyn Error>> {
        let mut child = Command::new(env!("CARGO_BIN_EXE_brasili"))
            .arg("mcp")
            .args(flags)
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .spawn()?;
        let stdout = BufReader::new(child.stdout.take().ok_or("stdout")?);
        let mut session = Self {
            child,
            stdout,
            next_id: 1,
        };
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

    /// The JSON text of a call that works.
    fn value(&mut self, name: &str, arguments: &Value) -> Result<Value, Box<dyn Error>> {
        let result = self.call(name, arguments)?;
        assert_eq!(result.get("isError"), Some(&json!(false)), "{result}");
        text_of(&result)
    }

    /// The error of a call that does not.
    fn error(&mut self, name: &str, arguments: &Value) -> Result<Value, Box<dyn Error>> {
        let result = self.call(name, arguments)?;
        assert_eq!(result.get("isError"), Some(&json!(true)), "{result}");
        Ok(text_of(&result)?.get("error").cloned().ok_or("error")?)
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

    let options = &tools["api_call"]["inputSchema"]["properties"]["options"]["properties"];
    assert_eq!(options["timeout"], json!({ "type": "integer" }));
    assert_eq!(options.get("baseUrl"), None);
    let args = &tools["build"]["inputSchema"]["properties"]["args"];
    assert_eq!(args["items"], json!({ "type": ["object"] }));
    let args = &tools["generate"]["inputSchema"]["properties"]["args"];
    assert_eq!(args["maxItems"], 0);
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
    let info = session.value(
        "inspect",
        &json!({ "domain": "pixCode", "op": "getInfo", "args": [code] }),
    )?;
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
