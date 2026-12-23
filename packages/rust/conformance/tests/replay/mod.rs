//! Starts `tools/replay/server.py`, which answers with the recorded fixtures, and reads the case
//! files. The tests of the command line use it too. Nothing here reaches a live API.

use std::error::Error;
use std::fs;
use std::io::{BufRead, BufReader};
use std::path::{Path, PathBuf};
use std::process::{Child, Command, Stdio};

use serde_json::Value;

/// The repo root. Mutation tests run in a copy of the workspace, so they name it.
pub fn repo_root() -> PathBuf {
    std::env::var_os("BRASIL_REPO_ROOT").map_or_else(
        || Path::new(env!("CARGO_MANIFEST_DIR")).join("../../.."),
        PathBuf::from,
    )
}

/// The cases Rust can state, from every file of a directory. A case with one of the `na_tags` of
/// `conformance.json` has a value the types rule out.
pub fn cases(dir: &str) -> Result<Vec<Value>, Box<dyn Error>> {
    const NOT_APPLICABLE: [&str; 3] = ["bad-option-value", "dynamic-only", "unknown-option"];
    let mut all = Vec::new();
    for entry in fs::read_dir(repo_root().join(dir))? {
        let doc: Value = serde_json::from_str(&fs::read_to_string(entry?.path())?)?;
        let package = get(&doc, "package").clone();
        all.extend(
            get(&doc, "cases")
                .as_array()
                .ok_or("cases")?
                .iter()
                .map(|case| {
                    let mut case = case.clone();
                    if let Some(map) = case.as_object_mut() {
                        map.insert("package".to_string(), package.clone()); // core or apis: a split domain has both (DEC-3)
                    }
                    case
                }),
        );
    }
    all.retain(|case| {
        let tags = get(case, "tags").as_array();
        let mut tags = tags.into_iter().flatten().filter_map(Value::as_str);
        !tags.any(|tag| NOT_APPLICABLE.contains(&tag))
    });
    Ok(all)
}

/// The value of a key, `null` when there is none.
pub fn get<'a>(value: &'a Value, key: &str) -> &'a Value {
    value.get(key).unwrap_or(&Value::Null)
}

/// The domain of a case.
pub fn domain(case: &Value) -> &str {
    let id = get(case, "fn").as_str().unwrap_or_default();
    id.split_once('.').map_or(id, |(domain, _)| domain)
}

/// A running replay server. It stops when its stdin closes.
pub struct Replay {
    _child: Child,
    port: String,
}

impl Replay {
    pub fn start() -> Result<Self, Box<dyn Error>> {
        let mut child = Command::new("python3")
            .arg("-I")
            .arg(repo_root().join("tools/replay/server.py"))
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .spawn()?;
        let mut line = String::new();
        BufReader::new(child.stdout.as_mut().ok_or("stdout")?).read_line(&mut line)?;
        let port = line.trim().strip_prefix("LISTENING ").ok_or("no port")?;
        Ok(Self {
            port: port.to_owned(),
            _child: child,
        })
    }

    /// The base URL that replays the fixture of a case. It ends in `/` when the case's own does.
    /// A case that must send no request keeps a base URL of its own.
    pub fn base_url(&self, case: &Value) -> String {
        let own = get(get(case, "options"), "baseUrl").as_str();
        if let (Some(url), Some("sem-requisicao")) = (own, get(case, "fixture").as_str()) {
            return url.to_owned();
        }
        let own = own.unwrap_or_default();
        let slash = if own.ends_with('/') { "/" } else { "" };
        format!("http://127.0.0.1:{}/{}{slash}", self.port, key(case))
    }

    /// What was wrong with the requests of a case. Empty when they were the recorded ones.
    pub fn unmet(&self, case: &Value) -> Result<String, Box<dyn Error>> {
        let url = format!("http://127.0.0.1:{}/_check/{}", self.port, key(case));
        Ok(ureq::get(url).call()?.body_mut().read_to_string()?)
    }
}

fn key(case: &Value) -> String {
    let text = |name: &str| get(case, name).as_str().unwrap_or_default();
    format!("{}/{}/{}", text("id"), domain(case), text("fixture"))
}
