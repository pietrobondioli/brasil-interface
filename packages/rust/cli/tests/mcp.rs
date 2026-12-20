//! Drives `brasili mcp` over stdio with JSON-RPC lines.

use std::io::{BufRead, BufReader, Write};
use std::process::{Child, ChildStdin, ChildStdout, Command, Stdio};

use serde_json::{Value, json};

struct Session {
    child: Child,
    stdin: ChildStdin,
    stdout: BufReader<ChildStdout>,
    next_id: u64,
}

impl Session {
    fn start() -> Self {
        let mut child = Command::new(env!("CARGO_BIN_EXE_brasili"))
            .arg("mcp")
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .spawn()
            .expect("brasili mcp runs");
        Self {
            stdin: child.stdin.take().expect("stdin"),
            stdout: BufReader::new(child.stdout.take().expect("stdout")),
            child,
            next_id: 1,
        }
    }

    fn send(&mut self, message: &Value) {
        let line = format!("{message}\n");
        self.stdin.write_all(line.as_bytes()).expect("write");
        self.stdin.flush().expect("flush");
    }

    /// Sends a request and returns its result.
    fn request(&mut self, method: &str, params: &Value) -> Value {
        let id = self.next_id;
        self.next_id += 1;
        self.send(&json!({ "jsonrpc": "2.0", "id": id, "method": method, "params": params }));
        loop {
            let mut line = String::new();
            assert!(
                self.stdout.read_line(&mut line).expect("read") > 0,
                "server closed"
            );
            let message: Value = serde_json::from_str(&line).expect("json line");
            if message["id"] == id {
                assert!(message.get("error").is_none(), "{message}");
                return message["result"].clone();
            }
        }
    }

    fn call(&mut self, name: &str, arguments: &Value) -> Value {
        self.request(
            "tools/call",
            &json!({ "name": name, "arguments": arguments }),
        )
    }
}

impl Drop for Session {
    fn drop(&mut self) {
        let _ = self.child.kill();
        let _ = self.child.wait();
    }
}

#[test]
fn lists_five_tools_and_calls_them() {
    let mut session = Session::start();
    let init = session.request(
        "initialize",
        &json!({
            "protocolVersion": "2025-06-18",
            "capabilities": {},
            "clientInfo": { "name": "test", "version": "0" }
        }),
    );
    assert!(init["capabilities"]["tools"].is_object(), "{init}");
    session.send(&json!({ "jsonrpc": "2.0", "method": "notifications/initialized" }));

    let listed = session.request("tools/list", &json!({}));
    let names: Vec<&str> = listed["tools"]
        .as_array()
        .expect("tools")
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
    );
    assert_eq!(valid["isError"], false, "{valid}");
    assert_eq!(valid["content"][0]["text"], "true");

    let info = session.call(
        "inspect",
        &json!({ "domain": "cpf", "op": "getInfo", "args": ["529.982.247-25"] }),
    );
    let text = info["content"][0]["text"].as_str().expect("text");
    let record: Value = serde_json::from_str(text).expect("json text");
    assert_eq!(record["fiscalRegion"], "7");

    let bad = session.call(
        "format",
        &json!({ "domain": "cpf", "op": "format", "args": ["123"] }),
    );
    assert_eq!(bad["isError"], true);
    let error: Value =
        serde_json::from_str(bad["content"][0]["text"].as_str().expect("text")).expect("json");
    assert_eq!(error["error"]["kind"], "invalid_input");

    // An op of another kind is not in this tool.
    let wrong = session.call(
        "format",
        &json!({ "domain": "cpf", "op": "isValid", "args": ["529.982.247-25"] }),
    );
    assert_eq!(wrong["isError"], true, "{wrong}");

    let api = session.call(
        "api_call",
        &json!({ "api": "ibge", "op": "listStates", "args": {} }),
    );
    assert_eq!(
        api["isError"], true,
        "api_call is off without --allow-network: {api}"
    );
}
