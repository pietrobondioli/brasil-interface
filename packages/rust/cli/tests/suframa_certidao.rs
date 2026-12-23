//! The `suframa` and `certidao` functions through the command line: the text output and the error
//! kinds. The shared cases already run through the binary (`cli_smoke.rs`); these pin what a person
//! reads, and `suframa generate`, which no shared case calls.

use std::error::Error;
use std::process::{Command, Output};

use serde_json::Value;

type TestResult = Result<(), Box<dyn Error>>;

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

#[test]
fn suframa_generate_prints_a_nine_digit_value_that_is_valid() -> TestResult {
    let value = stdout_of(&["suframa", "generate"], 0)?
        .trim_end()
        .to_owned();
    assert!(
        value.len() == 9 && value.bytes().all(|b| b.is_ascii_digit()),
        "{value}"
    );
    assert!(!value.starts_with("00"), "{value}");
    assert_eq!(stdout_of(&["suframa", "is-valid", &value], 0)?, "true\n");
    Ok(())
}

#[test]
fn suframa_format_and_parse_pad_eight_digits_to_nine() -> TestResult {
    assert_eq!(
        stdout_of(&["suframa", "format", "12345678"], 0)?,
        "012345678\n"
    );
    assert_eq!(
        stdout_of(&["suframa", "parse", "12345678"], 0)?,
        "012345678\n"
    );
    assert_eq!(
        error_kind(&["suframa", "parse", "1234.5678"])?,
        "invalid_input"
    );
    Ok(())
}

#[test]
fn certidao_format_and_parse_print_the_mask_and_the_digits() -> TestResult {
    assert_eq!(
        stdout_of(&["certidao", "format", "1234562000000188"], 0)?,
        "123456.2.0000001-88\n"
    );
    assert_eq!(
        stdout_of(&["certidao", "parse", "123456.2.0000001-88"], 0)?,
        "1234562000000188\n"
    );
    Ok(())
}

#[test]
fn certidao_bad_values_name_their_error_kind() -> TestResult {
    assert_eq!(
        error_kind(&["certidao", "format", "123456.2.000001-88"])?,
        "invalid_input"
    );
    assert_eq!(
        error_kind(&["certidao", "get-info", "123456.2.0000001-87"])?,
        "invalid_check_digit"
    );
    Ok(())
}
