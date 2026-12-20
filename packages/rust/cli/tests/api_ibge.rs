//! `brasili api ibge` against the recorded fixtures on the replay server. Nothing calls the network.

use std::io::{BufRead, BufReader};
use std::path::PathBuf;
use std::process::{Child, Command, Stdio};

use serde_json::Value;

struct Replay {
    child: Child,
    base_url: String,
}

impl Replay {
    fn start() -> Self {
        let root = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../..");
        let mut child = Command::new("python3")
            .arg("-I")
            .arg(root.join("tools/replay/server.py"))
            .arg("--fixtures")
            .arg(root.join("spec-draft/apis/ibge/fixtures"))
            .stdout(Stdio::piped())
            .spawn()
            .expect("python3 must be on PATH for the replay server");
        let mut line = String::new();
        BufReader::new(child.stdout.as_mut().expect("piped stdout"))
            .read_line(&mut line)
            .expect("replay server output");
        let port = line
            .trim()
            .strip_prefix("LISTENING ")
            .expect("replay server did not report its port");
        Self {
            child,
            base_url: format!("http://127.0.0.1:{port}/api/v1/localidades"),
        }
    }
}

impl Drop for Replay {
    fn drop(&mut self) {
        let _ = self.child.kill();
        let _ = self.child.wait();
    }
}

#[test]
fn list_states_prints_the_27_states_as_json() {
    let replay = Replay::start();
    let output = Command::new(env!("CARGO_BIN_EXE_brasili"))
        .args(["api", "ibge", "list-states", "--base-url", &replay.base_url])
        .output()
        .expect("brasili runs");
    assert_eq!(
        output.status.code(),
        Some(0),
        "{}",
        String::from_utf8_lossy(&output.stderr)
    );
    let states: Value = serde_json::from_slice(&output.stdout).expect("JSON");
    let states = states.as_array().expect("array");
    assert_eq!(states.len(), 27);
    let sp = states.iter().find(|s| s["code"] == "SP").expect("SP");
    assert_eq!(sp["id"], 35);
    assert_eq!(sp["region"]["code"], "SE");
}

#[test]
fn unknown_municipality_prints_null() {
    let replay = Replay::start();
    let output = Command::new(env!("CARGO_BIN_EXE_brasili"))
        .args([
            "api",
            "ibge",
            "get-municipality",
            "9999999",
            "--base-url",
            &replay.base_url,
        ])
        .output()
        .expect("brasili runs");
    assert_eq!(output.status.code(), Some(0));
    assert_eq!(String::from_utf8_lossy(&output.stdout).trim(), "null");
}
