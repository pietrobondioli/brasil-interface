//! The passport and state commands through the command line: the generated number, the record
//! output, and the error kinds. The shared spec cases run through the binary too (`cli_smoke.rs`),
//! but not `passport generate`, which has no fixed value to compare with.

use std::error::Error;
use std::process::{Command, Output};

use serde_json::{Value, json};

type TestResult = Result<(), Box<dyn Error>>;

fn run(args: &[&str]) -> std::io::Result<Output> {
    Command::new(env!("CARGO_BIN_EXE_brasili"))
        .args(args)
        .output()
}

/// Stdout of a call that must exit 0.
fn stdout_of(args: &[&str]) -> Result<String, Box<dyn Error>> {
    let output = run(args)?;
    let stderr = String::from_utf8_lossy(&output.stderr);
    assert_eq!(output.status.code(), Some(0), "{args:?}: {stderr}");
    Ok(String::from_utf8(output.stdout)?)
}

/// The JSON that a call prints, for a call that must exit 0.
fn json_of(args: &[&str]) -> Result<Value, Box<dyn Error>> {
    Ok(serde_json::from_str(&stdout_of(args)?)?)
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

#[test]
fn passport_generate_prints_a_number_that_is_valid() -> TestResult {
    let printed = stdout_of(&["passport", "generate"])?;
    let number = printed.trim_end();
    assert_eq!(number.len(), 8, "{printed:?}");
    assert_eq!(stdout_of(&["passport", "is-valid", number])?, "true\n");
    Ok(())
}

#[test]
fn passport_format_and_parse_print_the_canonical_form() -> TestResult {
    assert_eq!(
        stdout_of(&["passport", "format", "fh 123456"])?,
        "FH123456\n"
    );
    assert_eq!(stdout_of(&["passport", "parse", "ab123456"])?, "AB123456\n");
    assert_eq!(
        error_kind(&["passport", "format", "FH12345"])?,
        "invalid_input"
    );
    Ok(())
}

#[test]
fn state_commands_print_records_and_name_their_error_kinds() -> TestResult {
    assert_eq!(
        json_of(&["state", "get-by-ibge-code", "35"])?,
        json!({ "ibgeCode": "35", "uf": "SP", "name": "São Paulo", "region": "SE" })
    );
    assert_eq!(json_of(&["state", "get-by-ibge-code", "99"])?, Value::Null);
    assert_eq!(stdout_of(&["state", "get-timezone", "AC"])?, "-05:00\n");
    assert_eq!(error_kind(&["state", "get-timezone", "AM"])?, "unsupported");
    assert_eq!(
        error_kind(&["state", "get-timezone", "XX"])?,
        "invalid_argument"
    );
    assert_eq!(
        json_of(&["state", "list-by-region", "CO"])?
            .as_array()
            .map(Vec::len),
        Some(4)
    );
    assert_eq!(
        error_kind(&["state", "list-by-region", "X"])?,
        "invalid_argument"
    );
    Ok(())
}
