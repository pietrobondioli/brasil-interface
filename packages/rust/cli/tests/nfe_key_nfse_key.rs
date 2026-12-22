//! The seven functions of `nfeKey` and `nfseKey` through the command line and `brasili mcp`: the
//! text output, the record fields, the error kinds and the tool dispatch. The shared spec cases
//! already run through the binary (`cli_smoke.rs`); these pin what a person and an MCP client read.

use std::error::Error;
use std::io::{BufRead, BufReader, Write};
use std::process::{Child, ChildStdout, Command, Output, Stdio};

use serde_json::{Value, json};

type TestResult = Result<(), Box<dyn Error>>;

const NFE_KEY: &str = "35260711222333000181550010000000011000000013";
const NFE_KEY_SPACED: &str = "3526 0711 2223 3300 0181 5500 1000 0000 0110 0000 0013";
const NFE_KEY_BAD_DIGIT: &str = "35260711222333000181550010000000011000000014";
const NFSE_KEY: &str = "35503082299999999000191000000000012326100000045674";
const NFSE_KEY_BAD_DIGIT: &str = "31062001251235800000112230000000173023019580208160";
const NFSE_KEY_BAD_FEDERAL_KIND: &str = "35503082399999999000191000000000012326100000045674";

fn run(args: &[&str]) -> std::io::Result<Output> {
    Command::new(env!("CARGO_BIN_EXE_brasili"))
        .args(args)
        .output()
}

/// Stdout of a call that must exit with `code`.
fn stdout_of(args: &[&str], code: i32) -> Result<String, Box<dyn Error>> {
    let output = run(args)?;
    let stderr = String::from_utf8_lossy(&output.stderr);
    assert_eq!(output.status.code(), Some(code), "{args:?}: {stderr}");
    Ok(String::from_utf8(output.stdout)?)
}

/// The error kind that `--json` prints for a call that must fail with exit 1.
fn error_kind(args: &[&str]) -> Result<String, Box<dyn Error>> {
    let mut words = args.to_vec();
    words.push("--json");
    let output = run(&words)?;
    assert_eq!(output.status.code(), Some(1), "{words:?}");
    let value: Value = serde_json::from_slice(&output.stdout)?;
    let kind = value.pointer("/error/kind").and_then(Value::as_str);
    Ok(kind.unwrap_or_default().to_owned())
}

/// The JSON that a text call prints, for a call that must exit 0.
fn json_of(args: &[&str]) -> Result<Value, Box<dyn Error>> {
    Ok(serde_json::from_str(&stdout_of(args, 0)?)?)
}

#[test]
fn predicates_print_true_or_false_and_exit_0() -> TestResult {
    assert_eq!(stdout_of(&["nfe-key", "is-valid", NFE_KEY], 0)?, "true\n");
    assert_eq!(
        stdout_of(&["nfe-key", "is-valid", NFE_KEY_SPACED], 0)?,
        "true\n"
    );
    assert_eq!(
        stdout_of(&["nfe-key", "is-valid", NFE_KEY_BAD_DIGIT], 0)?,
        "false\n"
    );
    assert_eq!(stdout_of(&["nfse-key", "is-valid", NFSE_KEY], 0)?, "true\n");
    assert_eq!(
        stdout_of(&["nfse-key", "is-valid", NFSE_KEY_BAD_FEDERAL_KIND], 0)?,
        "false\n"
    );
    assert_eq!(
        stdout_of(&["nfse-key", "is-valid", NFSE_KEY_BAD_DIGIT], 0)?,
        "false\n"
    );
    Ok(())
}

#[test]
fn format_and_parse_print_the_mask_and_the_canonical_form() -> TestResult {
    assert_eq!(
        stdout_of(&["nfe-key", "format", NFE_KEY], 0)?,
        format!("{NFE_KEY_SPACED}\n")
    );
    assert_eq!(
        stdout_of(
            &[
                "nfe-key",
                "format",
                "35260712abc34501de35550010000000011100000008"
            ],
            0
        )?,
        "3526 0712 ABC3 4501 DE35 5500 1000 0000 0111 0000 0008\n"
    );
    assert_eq!(
        stdout_of(&["nfe-key", "parse", NFE_KEY_SPACED], 0)?,
        format!("{NFE_KEY}\n")
    );
    assert_eq!(
        stdout_of(
            &[
                "nfse-key",
                "parse",
                "3550308 2299999999000 191000000000012326100000045674"
            ],
            0
        )?,
        format!("{NFSE_KEY}\n")
    );
    Ok(())
}

#[test]
fn get_info_prints_the_fields() -> TestResult {
    assert_eq!(
        json_of(&["nfe-key", "get-info", NFE_KEY])?,
        json!({
            "uf": "35",
            "yearMonth": "2026-07",
            "issuer": "11222333000181",
            "model": "55",
            "series": "001",
            "number": "000000001",
            "emissionType": "1",
            "numericCode": "00000001",
            "checkDigit": "3",
        })
    );
    assert_eq!(
        json_of(&["nfse-key", "get-info", NFSE_KEY])?,
        json!({
            "municipalityCode": "3550308",
            "environment": "2",
            "federalIdKind": "2",
            "federalId": "99999999000191",
            "number": "0000000000123",
            "yearMonth": "2026-10",
            "series": "00000",
            "randomCode": "4567",
            "checkDigit": "4",
        })
    );
    Ok(())
}

#[test]
fn bad_values_name_their_error_kind() -> TestResult {
    assert_eq!(
        error_kind(&["nfe-key", "get-info", NFE_KEY_BAD_DIGIT])?,
        "invalid_check_digit"
    );
    assert_eq!(
        error_kind(&["nfse-key", "get-info", NFSE_KEY_BAD_DIGIT])?,
        "invalid_check_digit"
    );
    assert_eq!(
        error_kind(&["nfse-key", "get-info", NFSE_KEY_BAD_FEDERAL_KIND])?,
        "invalid_input"
    );
    assert_eq!(error_kind(&["nfe-key", "format", "3526"])?, "invalid_input");
    assert_eq!(error_kind(&["nfe-key", "parse", ""])?, "invalid_input");
    assert_eq!(
        error_kind(&[
            "nfse-key",
            "parse",
            "NFS35503082299999999000191000000000012326100000045674"
        ])?,
        "invalid_input"
    );
    Ok(())
}

#[test]
fn nfse_key_has_no_format_command() -> TestResult {
    let output = run(&["nfse-key", "format", NFSE_KEY])?;
    assert_eq!(output.status.code(), Some(2));
    Ok(())
}

/// A `brasili mcp` session on the legacy 2025-06-18 handshake, over stdio.
struct Mcp {
    child: Child,
    stdout: BufReader<ChildStdout>,
    next_id: u64,
}

impl Mcp {
    fn start() -> Result<Self, Box<dyn Error>> {
        let mut child = Command::new(env!("CARGO_BIN_EXE_brasili"))
            .arg("mcp")
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .spawn()?;
        let stdout = BufReader::new(child.stdout.take().ok_or("stdout")?);
        let mut mcp = Self {
            child,
            stdout,
            next_id: 1,
        };
        let init = mcp.request(
            "initialize",
            &json!({
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": { "name": "test", "version": "0" }
            }),
        )?;
        assert!(init.pointer("/capabilities/tools").is_some(), "{init}");
        mcp.send(&json!({ "jsonrpc": "2.0", "method": "notifications/initialized" }))?;
        Ok(mcp)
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

    /// The tool of this name, as `tools/list` describes it.
    fn tool(&mut self, name: &str) -> Result<Value, Box<dyn Error>> {
        let listed = self.request("tools/list", &json!({}))?;
        let tools = listed
            .get("tools")
            .and_then(Value::as_array)
            .ok_or("tools")?;
        Ok(tools
            .iter()
            .find(|t| t["name"] == name)
            .ok_or("tool")?
            .clone())
    }

    /// The parsed text of a call that works.
    fn value(&mut self, name: &str, arguments: &Value) -> Result<Value, Box<dyn Error>> {
        let result = self.call(name, arguments)?;
        assert_eq!(result.get("isError"), Some(&json!(false)), "{result}");
        let text = text_of(&result)?;
        if let Some(structured) = result.get("structuredContent") {
            assert_eq!(structured, &text, "{result}");
        }
        Ok(text)
    }

    /// The error object of a call that fails.
    fn error(&mut self, name: &str, arguments: &Value) -> Result<Value, Box<dyn Error>> {
        let result = self.call(name, arguments)?;
        assert_eq!(result.get("isError"), Some(&json!(true)), "{result}");
        let text = text_of(&result)?;
        Ok(text.get("error").cloned().ok_or("error")?)
    }
}

impl Drop for Mcp {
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
fn the_nfe_and_nfse_tools_reach_the_library() -> TestResult {
    let mut mcp = Mcp::start()?;
    for (tool, arguments, want) in [
        (
            "validate",
            json!({ "domain": "nfeKey", "op": "isValid", "args": [NFE_KEY] }),
            json!(true),
        ),
        (
            "validate",
            json!({ "domain": "nfeKey", "op": "isValid", "args": [NFE_KEY_BAD_DIGIT] }),
            json!(false),
        ),
        (
            "validate",
            json!({ "domain": "nfseKey", "op": "isValid", "args": [NFSE_KEY] }),
            json!(true),
        ),
        (
            "format",
            json!({ "domain": "nfeKey", "op": "format", "args": [NFE_KEY] }),
            json!(NFE_KEY_SPACED),
        ),
        (
            "parse",
            json!({ "domain": "nfeKey", "op": "parse", "args": [NFE_KEY_SPACED] }),
            json!(NFE_KEY),
        ),
        (
            "parse",
            json!({ "domain": "nfseKey", "op": "parse", "args": [NFSE_KEY] }),
            json!(NFSE_KEY),
        ),
        (
            "inspect",
            json!({ "domain": "nfeKey", "op": "getInfo", "args": [NFE_KEY] }),
            json!({
                "uf": "35",
                "yearMonth": "2026-07",
                "issuer": "11222333000181",
                "model": "55",
                "series": "001",
                "number": "000000001",
                "emissionType": "1",
                "numericCode": "00000001",
                "checkDigit": "3",
            }),
        ),
        (
            "inspect",
            json!({ "domain": "nfseKey", "op": "getInfo", "args": [NFSE_KEY] }),
            json!({
                "municipalityCode": "3550308",
                "environment": "2",
                "federalIdKind": "2",
                "federalId": "99999999000191",
                "number": "0000000000123",
                "yearMonth": "2026-10",
                "series": "00000",
                "randomCode": "4567",
                "checkDigit": "4",
            }),
        ),
    ] {
        assert_eq!(mcp.value(tool, &arguments)?, want, "{arguments}");
    }
    for (tool, arguments, kind) in [
        (
            "inspect",
            json!({ "domain": "nfeKey", "op": "getInfo", "args": [NFE_KEY_BAD_DIGIT] }),
            "invalid_check_digit",
        ),
        (
            "inspect",
            json!({ "domain": "nfseKey", "op": "getInfo", "args": [NFSE_KEY_BAD_FEDERAL_KIND] }),
            "invalid_input",
        ),
        (
            "format",
            json!({ "domain": "nfeKey", "op": "format", "args": ["3526"] }),
            "invalid_input",
        ),
    ] {
        assert_eq!(mcp.error(tool, &arguments)?["kind"], kind, "{arguments}");
    }
    Ok(())
}

#[test]
fn the_tools_offer_the_nfe_and_nfse_operations_they_have() -> TestResult {
    let mut mcp = Mcp::start()?;
    let format = mcp.tool("format")?;
    let variants = format["inputSchema"]["oneOf"]
        .as_array()
        .ok_or("format oneOf")?;
    assert!(
        variants
            .iter()
            .any(|v| v["properties"]["domain"]["const"] == "nfeKey")
    );
    assert!(
        !variants
            .iter()
            .any(|v| v["properties"]["domain"]["const"] == "nfseKey")
    );

    let validate = mcp.tool("validate")?;
    let variants = validate["inputSchema"]["oneOf"]
        .as_array()
        .ok_or("validate oneOf")?;
    assert!(variants.iter().any(|v| {
        v["properties"]["domain"]["const"] == "nfseKey"
            && v["properties"]["op"]["const"] == "isValid"
    }));
    Ok(())
}
