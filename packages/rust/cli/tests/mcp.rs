//! Drives `brasili mcp` over stdio with JSON-RPC lines.

use std::error::Error;
use std::io::{BufRead, BufReader, Write};
use std::process::{Child, ChildStdout, Command, Stdio};

use serde_json::{Value, json};

type TestResult = Result<(), Box<dyn Error>>;

struct Session {
    child: Child,
    stdout: BufReader<ChildStdout>,
    next_id: u64,
}

impl Session {
    fn start() -> Result<Self, Box<dyn Error>> {
        let mut child = Command::new(env!("CARGO_BIN_EXE_brasili"))
            .arg("mcp")
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .spawn()?;
        let stdout = BufReader::new(child.stdout.take().ok_or("stdout")?);
        Ok(Self {
            child,
            stdout,
            next_id: 1,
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
}

impl Drop for Session {
    /// Closing stdin ends the server cleanly, so its coverage is written.
    fn drop(&mut self) {
        drop(self.child.stdin.take());
        let _ = self.child.wait();
    }
}

#[test]
fn lists_five_tools_and_calls_them() -> TestResult {
    let mut session = Session::start()?;
    let init = session.request(
        "initialize",
        &json!({
            "protocolVersion": "2025-06-18",
            "capabilities": {},
            "clientInfo": { "name": "test", "version": "0" }
        }),
    )?;
    assert!(init["capabilities"]["tools"].is_object(), "{init}");
    session.send(&json!({ "jsonrpc": "2.0", "method": "notifications/initialized" }))?;

    let listed = session.request("tools/list", &json!({}))?;
    let names: Vec<&str> = listed["tools"]
        .as_array()
        .ok_or("tools")?
        .iter()
        .filter_map(|tool| tool["name"].as_str())
        .collect();
    assert_eq!(
        names,
        ["validate", "format", "parse", "generate", "inspect"]
    );

    let valid = session.call(
        "validate",
        &json!({ "domain": "cpf", "op": "isValid", "args": ["529.982.247-25"] }),
    )?;
    assert_eq!(valid["isError"], false, "{valid}");
    assert_eq!(valid["content"][0]["text"], "true");

    let info = session.call(
        "inspect",
        &json!({ "domain": "cpf", "op": "getInfo", "args": ["529.982.247-25"] }),
    )?;
    let text = info["content"][0]["text"].as_str().ok_or("text")?;
    let record: Value = serde_json::from_str(text)?;
    assert_eq!(record["fiscalRegion"], "7");

    let bad = session.call(
        "format",
        &json!({ "domain": "cpf", "op": "format", "args": ["123"] }),
    )?;
    assert_eq!(bad["isError"], true);
    let error: Value = serde_json::from_str(bad["content"][0]["text"].as_str().ok_or("text")?)?;
    assert_eq!(error["error"]["kind"], "invalid_input");

    // An op of another kind is not in this tool.
    let wrong = session.call(
        "format",
        &json!({ "domain": "cpf", "op": "isValid", "args": ["529.982.247-25"] }),
    )?;
    assert_eq!(wrong["isError"], true, "{wrong}");

    let api = session.call(
        "api_call",
        &json!({ "api": "ibge", "op": "listStates", "args": {} }),
    )?;
    assert_eq!(
        api["isError"], true,
        "api_call is off without --allow-network: {api}"
    );
    Ok(())
}

/// One `brasili mcp` session with the given flags, initialised and ready for calls.
fn started(flags: &[&str]) -> Result<Session, Box<dyn Error>> {
    let mut child = Command::new(env!("CARGO_BIN_EXE_brasili"))
        .arg("mcp")
        .args(flags)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .spawn()?;
    let stdout = BufReader::new(child.stdout.take().ok_or("stdout")?);
    let mut session = Session {
        child,
        stdout,
        next_id: 1,
    };
    session.request(
        "initialize",
        &json!({ "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": { "name": "t", "version": "0" } }),
    )?;
    session.send(&json!({ "jsonrpc": "2.0", "method": "notifications/initialized" }))?;
    Ok(session)
}

/// The text of a tool result, parsed as JSON.
fn error_of(result: &Value) -> Result<Value, Box<dyn Error>> {
    assert_eq!(result["isError"], true, "{result}");
    let text = result
        .pointer("/content/0/text")
        .and_then(Value::as_str)
        .ok_or("text")?;
    Ok(serde_json::from_str(text)?)
}

#[test]
fn bad_calls_are_error_results_with_spec_kinds() -> TestResult {
    let mut session = started(&[])?;
    let cases = [
        json!({ "domain": "nope", "op": "x", "args": [] }),
        json!({ "domain": "cpf", "op": "isValid", "args": "x" }),
        json!({ "domain": "cpf", "op": "isValid", "args": [] }),
        json!({ "domain": "cpf", "op": "generate", "args": ["x"] }),
        json!({ "domain": "cpf", "op": "isValid", "args": ["x"], "options": "x" }),
        json!({ "domain": "cpf", "op": "isValid", "args": ["x"], "options": { "bogus": true } }),
        json!({ "domain": "cpf", "op": "generate", "args": [], "options": { "formatted": "yes" } }),
        json!({ "domain": "voterId", "op": "isValid", "args": ["x"], "options": { "mode": "loose" } }),
        json!({ "domain": "voterId", "op": "isValid", "args": ["x"], "options": { "mode": 1 } }),
    ];
    for arguments in cases {
        let result = session.call("validate", &arguments)?;
        let error = error_of(&result)?;
        assert!(error["error"]["kind"].is_string(), "{arguments}: {result}");
    }
    // Each option check of the generated dispatch, on the tool that owns the op.
    let refused = [
        (
            "format",
            json!({ "domain": "cpf", "op": "format", "args": ["x"], "options": { "obfuscate": "x" } }),
        ),
        (
            "generate",
            json!({ "domain": "cpf", "op": "generate", "args": [], "options": { "formatted": "x" } }),
        ),
        (
            "generate",
            json!({ "domain": "cnpj", "op": "generate", "args": [], "options": { "formatted": "x" } }),
        ),
        (
            "generate",
            json!({ "domain": "pis", "op": "generate", "args": [], "options": { "formatted": "x" } }),
        ),
    ];
    for (tool, arguments) in refused {
        let result = session.call(tool, &arguments)?;
        assert_eq!(
            error_of(&result)?["error"]["kind"],
            "invalid_argument",
            "{arguments}"
        );
    }
    // generate takes no value: no args is right, one arg is an error.
    let made = session.call(
        "generate",
        &json!({ "domain": "cpf", "op": "generate", "args": [] }),
    )?;
    assert_eq!(made["isError"], false, "{made}");
    let refused = session.call(
        "generate",
        &json!({ "domain": "cpf", "op": "generate", "args": ["x"] }),
    )?;
    assert_eq!(error_of(&refused)?["error"]["kind"], "invalid_argument");
    Ok(())
}

#[test]
fn api_call_is_listed_and_checked_with_network_allowed() -> TestResult {
    let mut session = started(&["--allow-network"])?;
    let listed = session.request("tools/list", &json!({}))?;
    let names: Vec<&str> = listed["tools"]
        .as_array()
        .ok_or("tools")?
        .iter()
        .filter_map(|tool| tool["name"].as_str())
        .collect();
    assert!(names.contains(&"api_call"), "{names:?}");

    let cases = [
        json!({ "api": "ibge", "op": "nope", "args": {} }),
        json!({ "api": "ibge", "op": "listMunicipalities", "args": "x" }),
        json!({ "api": "ibge", "op": "listMunicipalities", "args": {} }),
        json!({ "api": "ibge", "op": "getMunicipality", "args": { "code": "abc" } }),
        json!({ "api": "ibge", "op": "listMunicipalities" }),
        json!({ "api": "ibge", "op": "getMunicipality", "args": {} }),
    ];
    for arguments in cases {
        let result = session.call("api_call", &arguments)?;
        let error = error_of(&result)?;
        assert_eq!(error["error"]["kind"], "invalid_argument", "{arguments}");
    }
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
