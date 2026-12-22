//! The nine functions of `cep`, `email` and `licensePlate` through the command line: the text
//! output, the `--json` output and the error kinds. The shared cases already run through the
//! binary (`cli_smoke.rs`); these pin what a person reads.

use std::error::Error;
use std::process::{Command, Output};

use serde_json::{Value, json};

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
fn convert_to_mercosul_prints_the_mercosul_plate() -> TestResult {
    let out = stdout_of(&["license-plate", "convert-to-mercosul", "ABC1234"], 0)?;
    assert_eq!(out, "ABC1C34\n");
    let out = stdout_of(&["license-plate", "convert-to-mercosul", "ABC1D23"], 0)?;
    assert_eq!(out, "ABC1D23\n");
    Ok(())
}

#[test]
fn predicates_print_true_or_false_and_exit_0() -> TestResult {
    assert_eq!(stdout_of(&["cep", "is-valid", "01311-000"], 0)?, "true\n");
    assert_eq!(stdout_of(&["cep", "is-valid", "1310100"], 0)?, "false\n");
    assert_eq!(
        stdout_of(&["email", "is-valid", "user@-example.com"], 0)?,
        "false\n"
    );
    assert_eq!(
        stdout_of(&["email", "is-valid", "pietro@example.com"], 0)?,
        "true\n"
    );
    assert_eq!(
        stdout_of(&["license-plate", "is-valid", "ABC1D23"], 0)?,
        "true\n"
    );
    assert_eq!(
        stdout_of(&["license-plate", "is-valid", "ABC/1234"], 0)?,
        "false\n"
    );
    Ok(())
}

#[test]
fn format_prints_the_display_mask() -> TestResult {
    assert_eq!(stdout_of(&["cep", "format", "01310100"], 0)?, "01310-100\n");
    assert_eq!(
        stdout_of(&["license-plate", "format", "abc1234"], 0)?,
        "ABC-1234\n"
    );
    assert_eq!(
        stdout_of(&["license-plate", "format", "abc1d23"], 0)?,
        "ABC1D23\n"
    );
    Ok(())
}

#[test]
fn get_format_prints_the_format_record() -> TestResult {
    let out = stdout_of(&["license-plate", "get-format", "ABC1234", "--json"], 0)?;
    assert_eq!(
        serde_json::from_str::<Value>(&out)?,
        json!({ "returns": { "format": "legacy" } })
    );
    let out = stdout_of(&["license-plate", "get-format", "ABC1D23", "--json"], 0)?;
    assert_eq!(
        serde_json::from_str::<Value>(&out)?,
        json!({ "returns": { "format": "mercosul" } })
    );
    Ok(())
}

#[test]
fn generate_prints_a_value_of_the_chosen_shape() -> TestResult {
    let line = |args: &[&str]| -> Result<String, Box<dyn Error>> {
        Ok(stdout_of(args, 0)?.trim_end().to_owned())
    };
    let cep = line(&["cep", "generate"])?;
    assert!(
        cep.len() == 8 && cep.bytes().all(|b| b.is_ascii_digit()),
        "{cep}"
    );
    let masked = line(&["cep", "generate", "--formatted"])?;
    assert!(
        masked.len() == 9 && masked.as_bytes()[5] == b'-',
        "{masked}"
    );

    let mercosul = line(&["license-plate", "generate"])?;
    assert!(
        mercosul.len() == 7 && mercosul.as_bytes()[4].is_ascii_uppercase(),
        "{mercosul}"
    );
    let legacy = line(&[
        "license-plate",
        "generate",
        "--plate-format",
        "legacy",
        "--formatted",
    ])?;
    assert!(
        legacy.len() == 8 && legacy.as_bytes()[3] == b'-',
        "{legacy}"
    );
    Ok(())
}

#[test]
fn a_bad_value_is_invalid_input() -> TestResult {
    assert_eq!(error_kind(&["cep", "format", "1310100"])?, "invalid_input");
    assert_eq!(
        error_kind(&["license-plate", "convert-to-mercosul", "ABC123"])?,
        "invalid_input"
    );
    assert_eq!(
        error_kind(&["license-plate", "get-format", ""])?,
        "invalid_input"
    );
    Ok(())
}

#[test]
fn a_bad_enum_option_is_a_usage_error_on_the_command_line() -> TestResult {
    let output = run(&["license-plate", "generate", "--plate-format", "mercosu"])?;
    assert_eq!(output.status.code(), Some(2));
    Ok(())
}

#[test]
fn a_failed_text_call_names_the_function_on_stderr() -> TestResult {
    let output = run(&["cep", "format", "1310100"])?;
    assert_eq!(output.status.code(), Some(1));
    assert_eq!(output.stdout, Vec::<u8>::new());
    let stderr = String::from_utf8_lossy(&output.stderr);
    assert!(
        stderr.starts_with("cep.format: invalid_input: "),
        "{stderr}"
    );
    Ok(())
}

#[test]
fn an_option_the_function_does_not_take_is_a_usage_error() -> TestResult {
    let output = run(&["email", "is-valid", "a@b", "--mode", "strict"])?;
    assert_eq!(output.status.code(), Some(2));
    Ok(())
}
