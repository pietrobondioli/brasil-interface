//! In-process checks of the eval program. Every spec case goes through the handler the eval
//! binary uses, and is judged as `tools/conformance/run.py` judges it.

use std::collections::BTreeSet;
use std::error::Error;
use std::fs;
use std::io::{self, Write};
use std::path::{Path, PathBuf};

use regex::Regex;
use serde_json::{Value, json};

use brasil_interface_conformance::{generated, respond_with, serve};

type TestResult = Result<(), Box<dyn Error>>;

fn respond(line: &str) -> Value {
    respond_with(line, generated::dispatch)
}

/// The repo root: the first ancestor of this crate that has `spec-draft/cases`.
fn repo_root() -> Result<PathBuf, Box<dyn Error>> {
    if let Some(root) = std::env::var_os("BRASIL_REPO_ROOT") {
        return Ok(PathBuf::from(root));
    }
    let root = Path::new(env!("CARGO_MANIFEST_DIR"))
        .ancestors()
        .find(|dir| dir.join("spec-draft/cases").is_dir())
        .ok_or("spec-draft/cases above the crate")?;
    Ok(root.to_path_buf())
}

fn read_json(path: &Path) -> Result<Value, Box<dyn Error>> {
    Ok(serde_json::from_str(&fs::read_to_string(path)?)?)
}

/// Every case file under `spec-draft/cases`, sorted by name.
fn case_docs(root: &Path) -> Result<Vec<Value>, Box<dyn Error>> {
    let mut files: Vec<PathBuf> = Vec::new();
    for entry in fs::read_dir(root.join("spec-draft/cases"))? {
        files.push(entry?.path());
    }
    files.retain(|path| path.extension().is_some_and(|ext| ext == "json"));
    files.sort();
    files.iter().map(|path| read_json(path)).collect()
}

/// Why a reply does not meet a case, or `None` (the rules of `run.py` `check`).
fn verdict(case: &Value, got: &Value) -> Result<Option<String>, Box<dyn Error>> {
    let expect = &case["expect"];
    if let Some(error) = expect.get("error") {
        let want = json!({ "error": { "kind": error["kind"], "function": case["fn"] } });
        return Ok((got != &want).then(|| format!("want {want}, got {got}")));
    }
    if let Some(pattern) = expect.get("matches").and_then(Value::as_str) {
        let full = Regex::new(&format!(r"\A(?:{pattern})\z"))?;
        let ok = got["returns"]
            .as_str()
            .is_some_and(|text| full.is_match(text));
        return Ok((!ok).then(|| format!("{got} !~ /{pattern}/")));
    }
    let want = json!({ "returns": expect["returns"] });
    Ok((got != &want).then(|| format!("want {want}, got {got}")))
}

#[test]
fn every_spec_case_passes() -> TestResult {
    let root = repo_root()?;
    let conformance: Value =
        read_json(&Path::new(env!("CARGO_MANIFEST_DIR")).join("../conformance.json"))?;
    let na_tags: BTreeSet<String> = conformance["na_tags"]
        .as_array()
        .ok_or("na_tags")?
        .iter()
        .filter_map(|tag| tag.as_str().map(str::to_owned))
        .collect();
    let mut ran = 0;
    let mut failures = Vec::new();
    for doc in case_docs(&root)? {
        for case in doc["cases"].as_array().ok_or("cases")? {
            let tagged_na = case["tags"]
                .as_array()
                .into_iter()
                .flatten()
                .filter_map(Value::as_str)
                .any(|tag| na_tags.contains(tag));
            if tagged_na || case["expect"].get("property").is_some() {
                continue;
            }
            ran += 1;
            let mut request = json!({ "fn": case["fn"], "args": case["args"] });
            if let Some(options) = case.get("options") {
                request["options"] = options.clone();
            }
            let got = respond(&request.to_string());
            if let Some(reason) = verdict(case, &got)? {
                failures.push(format!("{}: {reason}", case["id"]));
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

/// Requests the eval must answer with a crash, and a fragment of each crash message.
const CRASHES: &[(&str, &str)] = &[
    ("not json", "bad request: not json"),
    (r#"{"fn":"nope.isValid"}"#, "unknown function nope.isValid"),
    (r#"{"fn":"cpf"}"#, "unknown function cpf."),
    (r#"{"fn":"cpf.nope"}"#, "unknown function cpf.nope"),
    (r#"{"fn":"cnpj.nope"}"#, "unknown function cnpj.nope"),
    (r#"{"fn":"pis.nope"}"#, "unknown function pis.nope"),
    (r#"{"fn":"cnh.nope"}"#, "unknown function cnh.nope"),
    (r#"{"fn":"voterId.nope"}"#, "unknown function voterId.nope"),
    (r#"{"fn":"renavam.nope"}"#, "unknown function renavam.nope"),
    (
        r#"{"fn":"cpf.isValid","args":[1]}"#,
        "argument 0 is not a string",
    ),
    (
        r#"{"fn":"cpf.format","args":[1]}"#,
        "argument 0 is not a string",
    ),
    (
        r#"{"fn":"cpf.parse","args":[]}"#,
        "argument 0 is not a string",
    ),
    (
        r#"{"fn":"cpf.getInfo","args":[1]}"#,
        "argument 0 is not a string",
    ),
    (
        r#"{"fn":"cnpj.isValid","args":[1]}"#,
        "argument 0 is not a string",
    ),
    (
        r#"{"fn":"cnpj.format","args":[1]}"#,
        "argument 0 is not a string",
    ),
    (
        r#"{"fn":"cnpj.parse","args":[1]}"#,
        "argument 0 is not a string",
    ),
    (
        r#"{"fn":"pis.isValid","args":[1]}"#,
        "argument 0 is not a string",
    ),
    (
        r#"{"fn":"pis.format","args":[1]}"#,
        "argument 0 is not a string",
    ),
    (
        r#"{"fn":"pis.parse","args":[1]}"#,
        "argument 0 is not a string",
    ),
    (
        r#"{"fn":"cnh.isValid","args":[1]}"#,
        "argument 0 is not a string",
    ),
    (
        r#"{"fn":"cnh.parse","args":[1]}"#,
        "argument 0 is not a string",
    ),
    (
        r#"{"fn":"voterId.isValid","args":[1]}"#,
        "argument 0 is not a string",
    ),
    (
        r#"{"fn":"voterId.parse","args":[1]}"#,
        "argument 0 is not a string",
    ),
    (
        r#"{"fn":"voterId.getInfo","args":[1]}"#,
        "argument 0 is not a string",
    ),
    (
        r#"{"fn":"renavam.isValid","args":[1]}"#,
        "argument 0 is not a string",
    ),
    (
        r#"{"fn":"cpf.format","args":["x"],"options":{"obfuscate":1}}"#,
        "option obfuscate is not a boolean",
    ),
    (
        r#"{"fn":"cpf.generate","options":{"formatted":"yes"}}"#,
        "option formatted is not a boolean",
    ),
    (
        r#"{"fn":"cnpj.generate","options":{"formatted":1}}"#,
        "option formatted is not a boolean",
    ),
    (
        r#"{"fn":"pis.generate","options":{"formatted":1}}"#,
        "option formatted is not a boolean",
    ),
    (
        r#"{"fn":"voterId.isValid","args":["x"],"options":{"mode":1}}"#,
        "option mode is not a string",
    ),
    (
        r#"{"fn":"voterId.isValid","args":["x"],"options":{"mode":"loose"}}"#,
        "option mode=loose has no variant",
    ),
];

#[test]
fn bad_requests_and_arguments_are_crashes() {
    for &(request, want) in CRASHES {
        let got = respond(request);
        let crash = got["crash"].as_str().unwrap_or_default();
        assert!(
            crash.contains(want),
            "{request}: want crash {want:?}, got {got}"
        );
    }
}

#[test]
fn a_panic_in_dispatch_is_a_crash_not_an_exit() {
    let got = respond_with(r#"{"fn":"cpf.isValid","args":["x"]}"#, |_, _, _| {
        panic!("boom")
    });
    assert_eq!(got, json!({ "crash": "panic" }));
}

#[test]
fn serve_writes_one_reply_per_line() -> io::Result<()> {
    let input = "{\"fn\":\"cpf.isValid\",\"args\":[\"529.982.247-25\"]}\n\n";
    let mut output = Vec::new();
    serve(&mut input.as_bytes(), &mut output)?;
    assert_eq!(
        String::from_utf8_lossy(&output),
        "{\"returns\":true}\n{\"crash\":\"bad request: \"}\n"
    );
    Ok(())
}

#[test]
fn serve_stops_on_bad_input_or_a_failed_write() {
    assert!(serve(&mut &[0xff, b'\n'][..], &mut Vec::new()).is_err());
    assert!(serve(&mut &b"{}\n"[..], &mut Broken { write: true }).is_err());
    assert!(serve(&mut &b"{}\n"[..], &mut Broken { write: false }).is_err());
}

/// A writer that fails on `write`, or only on `flush`.
struct Broken {
    write: bool,
}

impl Write for Broken {
    fn write(&mut self, buf: &[u8]) -> io::Result<usize> {
        if self.write {
            Err(io::Error::other("write"))
        } else {
            Ok(buf.len())
        }
    }

    fn flush(&mut self) -> io::Result<()> {
        if self.write {
            Ok(())
        } else {
            Err(io::Error::other("flush"))
        }
    }
}
