//! The eight functions of `cfop`, `cest`, `cst` and `csosn` through the command line: the text
//! output, the record fields, the error kinds and the missing commands. The shared spec cases
//! already run through the binary (`cli_smoke.rs`); these pin what a person reads.

use std::error::Error;
use std::process::{Command, Output};

use serde_json::{Value, json};

type TestResult = Result<(), Box<dyn Error>>;

const CFOP_OUTBOUND: &str = "Venda de mercadoria adquirida ou recebida de terceiros, ou qualquer venda de mercadoria efetuada pelo MEI com exceção das saídas classificadas nos códigos 5.501, 5.502, 5.504 e 5.505.";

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
    assert_eq!(stdout_of(&["cfop", "is-valid", "5.102"], 0)?, "true\n");
    assert_eq!(stdout_of(&["cfop", "is-valid", "5.100"], 0)?, "false\n");
    assert_eq!(stdout_of(&["cst", "is-valid", "060"], 0)?, "true\n");
    assert_eq!(stdout_of(&["cst", "is-valid", "900"], 0)?, "false\n");
    assert_eq!(stdout_of(&["csosn", "is-valid", "102"], 0)?, "true\n");
    assert_eq!(stdout_of(&["csosn", "is-valid", "104"], 0)?, "false\n");
    Ok(())
}

#[test]
fn format_and_parse_print_the_mask_and_the_canonical_form() -> TestResult {
    assert_eq!(stdout_of(&["cfop", "format", "5102"], 0)?, "5.102\n");
    assert_eq!(stdout_of(&["cfop", "parse", "5.102"], 0)?, "5102\n");
    assert_eq!(stdout_of(&["cest", "format", "1000100"], 0)?, "10.001.00\n");
    assert_eq!(stdout_of(&["cest", "parse", "10 001 00"], 0)?, "1000100\n");
    Ok(())
}

#[test]
fn get_prints_the_record_or_null() -> TestResult {
    assert_eq!(
        json_of(&["cfop", "get", "5102"])?,
        json!({
            "code": "5.102",
            "description": CFOP_OUTBOUND,
            "direction": "outbound",
            "destination": "state",
        })
    );
    assert_eq!(json_of(&["cfop", "get", "1000"])?, Value::Null);
    assert_eq!(json_of(&["cfop", "get", "5-102"])?, Value::Null);
    Ok(())
}

#[test]
fn bad_values_name_their_error_kind() -> TestResult {
    assert_eq!(error_kind(&["cfop", "format", "510"])?, "invalid_input");
    assert_eq!(error_kind(&["cfop", "parse", "5-102"])?, "invalid_input");
    assert_eq!(
        error_kind(&["cest", "format", "10-001-00"])?,
        "invalid_input"
    );
    assert_eq!(error_kind(&["cest", "parse", ""])?, "invalid_input");
    Ok(())
}

#[test]
fn cest_is_valid_and_get_read_the_table() -> TestResult {
    assert_eq!(stdout_of(&["cest", "is-valid", "03.010.00"], 0)?, "true\n");
    assert_eq!(stdout_of(&["cest", "is-valid", "01.110.00"], 0)?, "false\n");
    assert!(stdout_of(&["cest", "get", "03.010.00"], 0)?.contains("\"items\""));
    Ok(())
}
