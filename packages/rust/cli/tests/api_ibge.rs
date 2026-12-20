//! `brasili api ibge` against the recorded fixtures on the replay server. Nothing calls the network.

use std::error::Error;
use std::io::{BufRead, BufReader};
use std::path::PathBuf;
use std::process::{Child, Command, Stdio};

use serde_json::Value;

type TestResult = Result<(), Box<dyn Error>>;

struct Replay {
    child: Child,
    base_url: String,
}

impl Replay {
    fn start() -> Result<Self, Box<dyn Error>> {
        let root = std::env::var_os("BRASIL_REPO_ROOT").map_or_else(
            || PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../.."),
            PathBuf::from,
        );
        let mut child = Command::new("python3")
            .arg("-I")
            .arg(root.join("tools/replay/server.py"))
            .arg("--fixtures")
            .arg(root.join("spec-draft/apis/ibge/fixtures"))
            .stdout(Stdio::piped())
            .spawn()?;
        let mut line = String::new();
        let stdout = child.stdout.as_mut().ok_or("piped stdout")?;
        BufReader::new(stdout).read_line(&mut line)?;
        let port = line
            .trim()
            .strip_prefix("LISTENING ")
            .ok_or("replay server did not report its port")?;
        Ok(Self {
            child,
            base_url: format!("http://127.0.0.1:{port}/api/v1/localidades"),
        })
    }
}

impl Drop for Replay {
    fn drop(&mut self) {
        let _ = self.child.kill();
        let _ = self.child.wait();
    }
}

#[test]
fn list_states_prints_the_27_states_as_json() -> TestResult {
    let replay = Replay::start()?;
    let output = Command::new(env!("CARGO_BIN_EXE_brasili"))
        .args(["api", "ibge", "list-states", "--base-url", &replay.base_url])
        .output()?;
    assert_eq!(
        output.status.code(),
        Some(0),
        "{}",
        String::from_utf8_lossy(&output.stderr)
    );
    let states: Value = serde_json::from_slice(&output.stdout)?;
    let states = states.as_array().ok_or("array")?;
    assert_eq!(states.len(), 27);
    let sp = states
        .iter()
        .find(|s| s["code"] == "SP")
        .ok_or("SP is listed")?;
    assert_eq!(sp["id"], 35);
    assert_eq!(sp["region"]["code"], "SE");
    Ok(())
}

#[test]
fn unknown_municipality_prints_null() -> TestResult {
    let replay = Replay::start()?;
    let output = Command::new(env!("CARGO_BIN_EXE_brasili"))
        .args([
            "api",
            "ibge",
            "get-municipality",
            "9999999",
            "--base-url",
            &replay.base_url,
        ])
        .output()?;
    assert_eq!(output.status.code(), Some(0));
    assert_eq!(String::from_utf8_lossy(&output.stdout).trim(), "null");
    Ok(())
}

fn brasili_api(replay: &Replay, args: &[&str]) -> Result<std::process::Output, Box<dyn Error>> {
    let mut command = Command::new(env!("CARGO_BIN_EXE_brasili"));
    command.args(["api", "ibge"]).args(args);
    command.args(["--base-url", &replay.base_url]);
    Ok(command.output()?)
}

#[test]
fn list_regions_and_municipalities_print_json() -> TestResult {
    let replay = Replay::start()?;
    let regions = brasili_api(&replay, &["list-regions"])?;
    assert_eq!(regions.status.code(), Some(0));
    let regions: Value = serde_json::from_slice(&regions.stdout)?;
    assert_eq!(regions.as_array().map(Vec::len), Some(5));

    let municipalities = brasili_api(&replay, &["list-municipalities", "rr"])?;
    assert_eq!(municipalities.status.code(), Some(0));
    let municipalities: Value = serde_json::from_slice(&municipalities.stdout)?;
    assert_eq!(municipalities[0]["name"], "Amajari");
    Ok(())
}

#[test]
fn an_upstream_error_prints_json_and_exits_1() -> TestResult {
    let replay = Replay::start()?;
    let output = brasili_api(&replay, &["list-municipalities", "PA"])?;
    assert_eq!(output.status.code(), Some(1));
    let error: Value = serde_json::from_slice(&output.stdout)?;
    assert_eq!(error["error"]["kind"], "rate_limited");
    assert_eq!(error["error"]["function"], "ibge.listMunicipalities");
    Ok(())
}

#[test]
fn an_unreachable_host_is_a_network_error_on_every_call() -> TestResult {
    // Port 9 refuses connections, so no request reaches a server.
    for args in [["list-states"], ["list-regions"]] {
        let output = Command::new(env!("CARGO_BIN_EXE_brasili"))
            .args(["api", "ibge"])
            .args(args)
            .args(["--base-url", "http://127.0.0.1:9/api/v1/localidades"])
            .output()?;
        assert_eq!(output.status.code(), Some(1), "{args:?}");
        let error: Value = serde_json::from_slice(&output.stdout)?;
        assert_eq!(error["error"]["kind"], "network", "{args:?}");
    }
    Ok(())
}

#[test]
fn a_bad_argument_is_refused_without_a_request() -> TestResult {
    let replay = Replay::start()?;
    let output = brasili_api(&replay, &["list-municipalities", "XX"])?;
    assert_eq!(output.status.code(), Some(1));
    let error: Value = serde_json::from_slice(&output.stdout)?;
    assert_eq!(error["error"]["kind"], "invalid_argument");
    assert_eq!(
        error["error"]["message"],
        "expected one of the 27 UF siglas"
    );
    Ok(())
}
