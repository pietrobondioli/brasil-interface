//! What the tests of `brasili explain` share: the binary, the values of the shared cases, and what
//! the library says of them.

use std::collections::BTreeSet;
use std::error::Error;
use std::fs;
use std::path::{Path, PathBuf};
use std::process::Command;

use brasil_interface::explain::{DOMAINS, Explain};
use brasili::call::{self, Request};
use brasili::generated::COMMANDS;
use serde_json::{Map, Value, json};

/// Exit code, stdout and stderr.
pub type Printed = (Option<i32>, String, String);

/// The domain and the arguments of each call.
pub type Calls = BTreeSet<(String, Vec<String>)>;

/// `brasili explain` with these arguments.
pub fn text(args: &[&str]) -> Result<Printed, Box<dyn Error>> {
    let out = Command::new(env!("CARGO_BIN_EXE_brasili"))
        .arg("explain")
        .args(args)
        .output()?;
    let (stdout, stderr) = (
        String::from_utf8(out.stdout)?,
        String::from_utf8(out.stderr)?,
    );
    Ok((out.status.code(), stdout, stderr))
}

/// The command line name of a domain.
pub fn cli_name(domain: &str) -> &'static str {
    let mut commands = COMMANDS.iter().copied().flatten();
    commands
        .find(|c| c.domain == domain)
        .map_or("", |c| c.cli_domain)
}

/// The items of an array, none when there is no such key.
pub fn list<'a>(value: &'a Value, key: &str) -> &'a [Value] {
    let items = value.get(key).and_then(Value::as_array);
    items.map_or(&[], Vec::as_slice)
}

/// The `spec` directory. Mutation tests run in a copy of the workspace, so they name the root.
pub fn spec() -> PathBuf {
    let root = std::env::var_os("BRASIL_REPO_ROOT").map_or_else(
        || Path::new(env!("CARGO_MANIFEST_DIR")).join("../../.."),
        PathBuf::from,
    );
    root.join("spec")
}

/// Every value of the shared cases of the explained domains, with its state for ie and rg.
pub fn values() -> Result<Calls, Box<dyn Error>> {
    let mut all = BTreeSet::new();
    for (name, explain) in DOMAINS {
        let count = match explain {
            Explain::Value(_) => 1,
            Explain::ValueAndUf(_) => 2,
        };
        let file = spec().join(format!("cases/{name}.json"));
        let doc: Value = serde_json::from_str(&fs::read_to_string(file)?)?;
        for case in list(&doc, "cases") {
            let args = list(case, "args").iter();
            let args: Option<Vec<String>> = args.map(|a| a.as_str().map(str::to_owned)).collect();
            let args = args.filter(|args| args.len() == count);
            all.extend(args.map(|args| ((*name).to_owned(), args)));
        }
    }
    Ok(all)
}

/// What the library says of a value: `isValid`, in the mode that checks the digit. Certidao has
/// no `isValid`, and its `getInfo` refuses a wrong digit.
pub fn library_accepts(domain: &str, args: &[String]) -> bool {
    let op = if domain == "certidao" {
        "getInfo"
    } else {
        "isValid"
    };
    let mut options = Map::new();
    if domain == "vin" {
        options.insert("mode".to_owned(), json!("strict"));
    }
    let args: Vec<Value> = args.iter().map(|arg| json!(arg)).collect();
    let id = format!("{domain}.{op}");
    let outcome = call::run(&Request {
        id: &id,
        args: &args,
        options: &options,
    });
    outcome.is_ok_and(|value| value != json!(false))
}
