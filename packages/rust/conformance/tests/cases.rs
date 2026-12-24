//! In-process checks of the eval program. Every spec case goes through the handler the eval
//! binary uses, and is judged as `tools/conformance/run.py` judges it.

mod replay;

use std::error::Error;
use std::io::{self, Write};
use std::sync::Mutex;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::thread;

use regex::Regex;
use serde_json::{Value, json};

use brasil_interface_conformance::{respond, respond_with, serve};
use replay::{Replay, cases, get};

type TestResult = Result<(), Box<dyn Error>>;

fn request(case: &Value, options: &Value) -> String {
    json!({ "fn": get(case, "fn"), "args": get(case, "args"), "options": options }).to_string()
}

/// Why a reply does not meet a case, or `None` (the rules of `run.py` `check`).
fn verdict(case: &Value, got: &Value) -> Result<Option<String>, Box<dyn Error>> {
    let expect = &get(case, "expect");
    if let Some(error) = expect.get("error") {
        let want = json!({ "kind": get(error, "kind"), "function": get(case, "fn") });
        let reply = get(got, "error");
        let plain = json!({ "kind": get(reply, "kind"), "function": get(reply, "function") });
        let waited = get(reply, "retryAfter").as_f64();
        // A Retry-After date is read a moment after the server wrote it. Only a case that names
        // retryAfter is judged on it.
        let named = get(error, "retryAfter");
        let ok = match (named.as_f64(), waited) {
            (Some(want), Some(got)) => (want - got).abs() <= 2.0,
            _ => named.is_null(),
        };
        return Ok((plain != want || !ok).then(|| format!("want {error}, got {got}")));
    }
    if let Some(pattern) = expect.get("matches").and_then(Value::as_str) {
        let full = Regex::new(&format!(r"\A(?:{pattern})\z"))?;
        let ok = get(got, "returns")
            .as_str()
            .is_some_and(|text| full.is_match(text));
        return Ok((!ok).then(|| format!("{got} !~ /{pattern}/")));
    }
    let want = json!({ "returns": get(expect, "returns") });
    Ok((got != &want).then(|| format!("want {want}, got {got}")))
}

fn failure(case: &Value, got: &Value) -> Option<String> {
    let reason = verdict(case, got).unwrap_or_else(|error| Some(error.to_string()))?;
    Some(format!("{}: {reason}", get(case, "id")))
}

fn assert_none(failures: &[String]) {
    let count = failures.len();
    assert!(count == 0, "{count} failures:\n{}", failures.join("\n"));
}

#[test]
fn every_core_case_passes() -> TestResult {
    let mut core = cases("spec/cases")?;
    core.retain(|c| {
        get(c, "package").as_str() == Some("core") && c["expect"].get("property").is_none()
    });
    assert!(core.len() > 600, "only {} cases", core.len());
    let failures: Vec<String> = core
        .iter()
        .filter_map(|c| {
            let options = c.get("options").cloned().unwrap_or_else(|| json!({}));
            failure(c, &respond(&request(c, &options)))
        })
        .collect();
    assert_none(&failures);
    Ok(())
}

/// One thread per case: a case with retries sleeps 3 seconds.
#[test]
fn every_network_case_passes() -> TestResult {
    let mut network = cases("spec/cases")?;
    network.retain(|c| get(c, "package").as_str() == Some("apis"));
    network.extend(cases("tools/replay/cases")?);
    assert!(network.len() > 80, "only {} cases", network.len());
    let replay = Replay::start()?;
    let run = |case: &Value| {
        let mut options = case.get("options").cloned().unwrap_or_else(|| json!({}));
        options["baseUrl"] = json!(replay.base_url(case));
        let got = respond(&request(case, &options));
        let unmet = replay.unmet(case).unwrap_or_else(|error| error.to_string());
        let requests = (!unmet.is_empty()).then(|| format!("{}: {unmet}", case["id"]));
        failure(case, &got).or(requests)
    };
    // At most 32 cases at once. More connections than the replay server's listen queue (128) get
    // their SYNs dropped, and the retry takes a second, which is the whole timeout of a timeout case.
    let failures = Mutex::new(Vec::new());
    let next = AtomicUsize::new(0);
    thread::scope(|scope| {
        for _ in 0..32 {
            scope.spawn(|| {
                while let Some(case) = network.get(next.fetch_add(1, Ordering::Relaxed)) {
                    let failure = run(case);
                    failures.lock().unwrap().extend(failure);
                }
            });
        }
    });
    let failures = failures.into_inner().unwrap();
    assert_none(&failures);
    Ok(())
}

#[test]
fn bad_requests_are_crashes() {
    for (request, want) in [
        ("not json", "bad request: not json"),
        (r#"{"fn":"nope.isValid"}"#, "unknown function nope.isValid"),
        (r#"{"fn":"cpf"}"#, "unknown function cpf"),
    ] {
        assert_eq!(respond(request), json!({ "crash": want }), "{request}");
    }
}

#[test]
fn a_request_rust_cannot_send_is_refused() {
    for (args, want) in [
        ("[1]", "not representable: argument 0 is not a string"),
        (r#"["72424561770","x"]"#, "args must be [value]"),
    ] {
        let request = format!(r#"{{"fn":"cpf.isValid","args":{args}}}"#);
        assert_eq!(respond(&request), json!({ "refused": want }), "{request}");
    }
}

#[test]
fn a_bad_option_is_invalid_argument_naming_it() {
    for (options, field) in [
        ("[]", "options"),
        (r#"{"mode":1}"#, "mode"),
        (r#"{"nope":1}"#, "nope"),
    ] {
        let request =
            format!(r#"{{"fn":"voterId.isValid","args":["102345670388"],"options":{options}}}"#);
        let got = respond(&request);
        assert_eq!(got["error"]["kind"], "invalid_argument", "{request}");
        assert_eq!(got["error"]["field"], field, "{request}");
    }
}

#[test]
fn a_null_options_value_means_no_options() {
    let got = respond(r#"{"fn":"voterId.isValid","args":["102345670388"],"options":null}"#);
    assert_eq!(
        got,
        respond(r#"{"fn":"voterId.isValid","args":["102345670388"]}"#)
    );
    let null_value =
        respond(r#"{"fn":"voterId.isValid","args":["102345670388"],"options":{"mode":null}}"#);
    assert_eq!(null_value, got);
}

#[test]
fn an_enum_string_is_read_exactly() {
    let got =
        respond(r#"{"fn":"voterId.isValid","args":["102345670388"],"options":{"mode":"STRICT"}}"#);
    assert_eq!(got["error"]["kind"], "invalid_argument", "{got}");
    assert_eq!(got["error"]["field"], "mode", "{got}");
}

#[test]
fn a_panic_in_dispatch_is_a_crash_not_an_exit() {
    let got = respond_with(r#"{"fn":"cpf.isValid","args":["x"]}"#, |_| panic!("boom"));
    assert_eq!(got, json!({ "crash": "panic" }));
}

#[test]
fn serve_writes_one_reply_per_line() -> io::Result<()> {
    let input = "{\"fn\":\"cpf.isValid\",\"args\":[\"724.245.617-70\"]}\n\n";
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
