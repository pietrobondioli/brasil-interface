//! Runs the shared spec cases through the real binary, and checks batch mode.

use std::error::Error;
use std::fs;
use std::io::Write;
use std::path::PathBuf;
use std::process::{Command, Output, Stdio};

use serde_json::{Value, json};

type TestResult = Result<(), Box<dyn Error>>;

fn bin() -> Command {
    Command::new(env!("CARGO_BIN_EXE_brasili"))
}

/// `voterId` -> `voter-id`, `isValid` -> `is-valid`.
fn kebab(ident: &str) -> String {
    let mut out = String::new();
    for (i, c) in ident.chars().enumerate() {
        if c.is_ascii_uppercase() {
            if i > 0 {
                out.push('-');
            }
            out.push(c.to_ascii_lowercase());
        } else {
            out.push(c);
        }
    }
    out
}

fn run(args: &[&str]) -> std::io::Result<Output> {
    bin().args(args).output()
}

#[test]
fn spec_cases_match_the_binary() -> TestResult {
    let dir = std::env::var_os("BRASIL_REPO_ROOT")
        .map_or_else(
            || PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../.."),
            PathBuf::from,
        )
        .join("spec-draft/cases");
    let mut files: Vec<PathBuf> = fs::read_dir(&dir)?
        .map(|entry| entry.map(|e| e.path()))
        .collect::<Result<_, _>>()?;
    files.retain(|path| path.extension().is_some_and(|ext| ext == "json"));
    files.sort();

    let mut ran = 0;
    let mut failures = Vec::new();
    for path in files {
        let doc: Value = serde_json::from_str(&fs::read_to_string(&path)?)?;
        for case in doc["cases"].as_array().ok_or("cases")? {
            let id = case["id"].as_str().ok_or("id")?;
            let tags: Vec<&str> = case["tags"]
                .as_array()
                .map(|tags| tags.iter().filter_map(Value::as_str).collect())
                .unwrap_or_default();
            if tags
                .iter()
                .any(|t| *t == "dynamic-only" || *t == "bad-option-value" || *t == "unknown-option")
            {
                continue;
            }
            let expect = &case["expect"];
            let Some((domain, op)) = case["fn"].as_str().and_then(|f| f.split_once('.')) else {
                continue;
            };
            let inputs: Vec<&str> = case["args"]
                .as_array()
                .ok_or("args")?
                .iter()
                .map(|a| a.as_str().ok_or("string argument"))
                .collect::<Result<_, _>>()?;
            let mut argv = vec![kebab(domain), kebab(op)];
            argv.extend(inputs.iter().map(|a| (*a).to_owned()));
            if let Some(options) = case["options"].as_object() {
                for (name, value) in options {
                    match value {
                        Value::Bool(true) => argv.push(format!("--{}", kebab(name))),
                        Value::Bool(false) => {}
                        Value::String(choice) => {
                            argv.push(format!("--{}", kebab(name)));
                            argv.push(choice.clone());
                        }
                        other => {
                            return Err(format!("{id}: unsupported option value {other}").into());
                        }
                    }
                }
            }
            argv.push("--json".to_owned());
            let output = bin().args(&argv).output()?;
            let stdout = String::from_utf8_lossy(&output.stdout).into_owned();

            let (want_code, want) = if let Some(returns) = expect.get("returns") {
                (0, json!({ "returns": returns }))
            } else if let Some(error) = expect.get("error") {
                (1, json!({ "error": { "kind": error["kind"] } }))
            } else {
                continue;
            };
            ran += 1;
            let got: Value = serde_json::from_str(stdout.trim()).unwrap_or(Value::Null);
            let matches = want.get("error").map_or_else(
                || got == want,
                |error| got["error"]["kind"] == error["kind"],
            );
            if output.status.code() != Some(want_code) || !matches {
                failures.push(format!(
                    "{id}: {argv:?} exit {:?} got {stdout}",
                    output.status.code()
                ));
            }
        }
    }
    assert!(ran > 200, "only {ran} cases ran");
    assert!(
        failures.is_empty(),
        "{} failures:\n{}",
        failures.len(),
        failures.join("\n")
    );
    Ok(())
}

fn batch(args: &[&str], input: &str) -> std::io::Result<Output> {
    let mut child = bin()
        .args(args)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()?;
    if let Some(mut stdin) = child.stdin.take() {
        stdin.write_all(input.as_bytes())?;
    }
    child.wait_with_output()
}

#[test]
fn batch_prints_one_line_per_value() -> TestResult {
    let output = batch(
        &["cpf", "is-valid", "-"],
        "529.982.247-25\n111.444.777-35\n000\n",
    )?;
    assert_eq!(output.status.code(), Some(0));
    assert_eq!(
        String::from_utf8_lossy(&output.stdout),
        "true\ntrue\nfalse\n"
    );
    Ok(())
}

#[test]
fn batch_reports_each_error_on_its_line_and_exits_1() -> TestResult {
    let output = batch(&["cpf", "parse", "-"], "529.982.247-25\n12\n")?;
    assert_eq!(output.status.code(), Some(1));
    assert_eq!(
        String::from_utf8_lossy(&output.stdout),
        "52998224725\ncpf.parse: invalid_input: wrong length or characters\n"
    );
    Ok(())
}

#[test]
fn usage_errors_exit_2() -> TestResult {
    assert_eq!(run(&["cpf", "is-valid"])?.status.code(), Some(2));
    assert_eq!(run(&["cpf", "generate", "x"])?.status.code(), Some(2));
    assert_eq!(
        run(&["voter-id", "is-valid", "1", "--mode", "loose"])?
            .status
            .code(),
        Some(2)
    );
    Ok(())
}

#[test]
fn generate_help_says_test_data_only() -> TestResult {
    let output = run(&["cpf", "generate", "--help"])?;
    let text = String::from_utf8_lossy(&output.stdout).to_lowercase();
    assert!(text.contains("test data only"), "{text}");
    assert!(text.contains("provenance: consensus"), "{text}");
    Ok(())
}

#[test]
fn a_failed_call_prints_its_error_on_stderr() -> TestResult {
    let output = run(&["cpf", "parse", "12"])?;
    assert_eq!(output.status.code(), Some(1));
    assert_eq!(output.stdout, Vec::<u8>::new());
    assert_eq!(
        String::from_utf8_lossy(&output.stderr),
        "cpf.parse: invalid_input: wrong length or characters\n"
    );
    Ok(())
}

#[test]
fn batch_stops_on_unreadable_input() -> TestResult {
    let output = batch(&["cpf", "is-valid", "-"], "")?;
    assert_eq!(output.status.code(), Some(0));
    let output = {
        let mut child = bin()
            .args(["cpf", "is-valid", "-"])
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::piped())
            .spawn()?;
        if let Some(mut stdin) = child.stdin.take() {
            stdin.write_all(&[0xff, b'\n'])?;
        }
        child.wait_with_output()?
    };
    assert_eq!(output.status.code(), Some(1));
    assert!(String::from_utf8_lossy(&output.stderr).contains("cannot read stdin"));
    Ok(())
}
