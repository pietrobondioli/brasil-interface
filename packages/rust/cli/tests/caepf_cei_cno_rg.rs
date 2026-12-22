//! The thirteen functions of `caepf`, `cei`, `cno` and `rg` through the command line: the text
//! output, the `--json` output and the error kinds. The shared cases already run through the
//! binary (`cli_smoke.rs`); these pin what a person reads. The `checkDigit` option is always
//! passed explicitly here.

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
fn predicates_print_true_or_false_and_exit_0() -> TestResult {
    assert_eq!(
        stdout_of(&["caepf", "is-valid", "12345678900100"], 0)?,
        "true\n"
    );
    assert_eq!(
        stdout_of(&["caepf", "is-valid", "12345678900101"], 0)?,
        "false\n"
    );
    assert_eq!(
        stdout_of(&["cei", "is-valid", "212345678916"], 0)?,
        "true\n"
    );
    assert_eq!(
        stdout_of(&["cei", "is-valid", "212345678917"], 0)?,
        "false\n"
    );
    assert_eq!(
        stdout_of(&["cno", "is-valid", "212345678916"], 0)?,
        "true\n"
    );
    assert_eq!(
        stdout_of(&["cno", "is-valid", "2123456789A6"], 0)?,
        "false\n"
    );
    assert_eq!(
        stdout_of(
            &["rg", "is-valid", "--check-digit", "24.598.981-1", "SP"],
            0
        )?,
        "false\n"
    );
    assert_eq!(
        stdout_of(
            &["rg", "is-valid", "--check-digit", "24.598.981-X", "SP"],
            0
        )?,
        "true\n"
    );
    assert_eq!(
        stdout_of(&["rg", "is-valid", "--check-digit", "M27998111", "MG"], 0)?,
        "true\n"
    );
    Ok(())
}

#[test]
fn format_and_parse_print_the_mask_and_the_canonical_form() -> TestResult {
    assert_eq!(
        stdout_of(&["caepf", "format", "12345678900100"], 0)?,
        "123.456.789/001-00\n"
    );
    assert_eq!(
        stdout_of(&["cei", "format", "212345678916"], 0)?,
        "21.234.56789/16\n"
    );
    assert_eq!(
        stdout_of(&["cno", "parse", "21.234.56789/16"], 0)?,
        "212345678916\n"
    );
    assert_eq!(
        stdout_of(&["rg", "format", "120300011", "SP"], 0)?,
        "12.030.001-1\n"
    );
    assert_eq!(
        stdout_of(&["rg", "format", "2799811-1", "RJ"], 0)?,
        "2.799.811-1\n"
    );
    assert_eq!(
        stdout_of(&["rg", "format", "27998111", "MG"], 0)?,
        "M27998111\n"
    );
    assert_eq!(
        stdout_of(&["rg", "parse", "1234567890", "RS"], 0)?,
        "1234567890\n"
    );
    Ok(())
}

#[test]
fn bad_values_and_ufs_name_their_error_kind() -> TestResult {
    assert_eq!(error_kind(&["caepf", "format", "123"])?, "invalid_input");
    assert_eq!(
        error_kind(&["rg", "format", "24.598.98X-1", "SP"])?,
        "invalid_input"
    );
    assert_eq!(
        error_kind(&["rg", "format", "12030001", "XX"])?,
        "invalid_argument"
    );
    assert_eq!(
        error_kind(&["rg", "is-valid", "--check-digit", "1234567890", "RS"])?,
        "unsupported"
    );
    Ok(())
}

#[test]
fn generate_prints_a_value_of_the_uf() -> TestResult {
    let mg = stdout_of(&["rg", "generate", "--uf", "MG"], 0)?;
    assert_eq!(mg.len(), 10, "{mg}");
    assert!(mg.starts_with('M'), "{mg}");
    let sp = stdout_of(&["rg", "generate", "--uf", "SP", "--formatted"], 0)?;
    assert_eq!(sp.trim_end().len(), 12, "{sp}");
    assert_eq!(
        error_kind(&["rg", "generate", "--uf", "RS"])?,
        "unsupported"
    );
    Ok(())
}

#[test]
fn check_digit_and_its_no_form_conflict_in_either_order() -> TestResult {
    for words in [
        [
            "rg",
            "is-valid",
            "--check-digit",
            "--no-check-digit",
            "24.598.981-X",
            "SP",
        ],
        [
            "rg",
            "is-valid",
            "--no-check-digit",
            "--check-digit",
            "24.598.981-X",
            "SP",
        ],
    ] {
        let output = run(&words)?;
        assert_eq!(output.status.code(), Some(2), "{words:?}");
    }
    Ok(())
}
