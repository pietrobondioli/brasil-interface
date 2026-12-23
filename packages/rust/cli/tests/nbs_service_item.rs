//! The functions of `nbs` and `serviceItem` through the command line: the text output, the record
//! fields, and the error kinds. The shared spec cases already run through the binary (`cli_smoke.rs`);
//! these pin what a person reads.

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

/// The JSON that a text call prints, for a call that must exit 0.
fn json_of(args: &[&str]) -> Result<Value, Box<dyn Error>> {
    Ok(serde_json::from_str(&stdout_of(args, 0)?)?)
}

#[test]
fn predicates_print_true_or_false_and_exit_0() -> TestResult {
    assert_eq!(
        stdout_of(&["nbs", "is-valid", "1.0101.11.00"], 0)?,
        "true\n"
    );
    assert_eq!(
        stdout_of(&["nbs", "is-valid", "1.0402.11.10"], 0)?,
        "false\n"
    );
    assert_eq!(
        stdout_of(&["service-item", "is-valid", "1.01"], 0)?,
        "true\n"
    );
    assert_eq!(
        stdout_of(&["service-item", "is-valid", "3.01"], 0)?,
        "false\n"
    );
    Ok(())
}

#[test]
fn format_and_parse_print_the_mask_and_the_canonical_form() -> TestResult {
    assert_eq!(
        stdout_of(&["nbs", "format", "101011100"], 0)?,
        "1.0101.11.00\n"
    );
    assert_eq!(
        stdout_of(&["nbs", "parse", "1.0101.11.00"], 0)?,
        "101011100\n"
    );
    Ok(())
}

#[test]
fn get_prints_the_record_or_null() -> TestResult {
    assert_eq!(
        json_of(&["nbs", "get", "1.0101.11.00"])?,
        json!({
            "code": "101011100",
            "title": "Serviços de construção de edificações residenciais de um e dois pavimentos",
        })
    );
    assert_eq!(json_of(&["nbs", "get", "1.0101.2"])?, Value::Null);
    assert_eq!(
        json_of(&["service-item", "get", "1.01"])?,
        json!({ "code": "1.01", "description": "Análise e desenvolvimento de sistemas." })
    );
    assert_eq!(json_of(&["service-item", "get", "3.01"])?, Value::Null);
    Ok(())
}

#[test]
fn a_wrong_shape_names_invalid_input() -> TestResult {
    assert_eq!(
        error_kind(&["nbs", "format", "1.0101.11"])?,
        "invalid_input"
    );
    assert_eq!(
        error_kind(&["nbs", "parse", "2.0101.11.00"])?,
        "invalid_input"
    );
    Ok(())
}
