//! Helpers the generated dispatch calls. Hand-written.

use brasil_interface::Error;
use serde_json::{Map, Value, json};

/// A string argument at `i`, or a crash.
pub fn text(args: &[Value], i: usize) -> Result<&str, String> {
    args.get(i)
        .and_then(Value::as_str)
        .ok_or_else(|| format!("argument {i} is not a string"))
}

/// A boolean option, `default` when absent.
pub fn flag(opts: &Map<String, Value>, name: &str, default: bool) -> Result<bool, String> {
    match opts.get(name) {
        None => Ok(default),
        Some(v) => v
            .as_bool()
            .ok_or_else(|| format!("option {name} is not a boolean")),
    }
}

/// An enum option as its spec string, `default` when absent.
pub fn choice<'a>(
    opts: &'a Map<String, Value>,
    name: &str,
    default: &'a str,
) -> Result<&'a str, String> {
    match opts.get(name) {
        None => Ok(default),
        Some(v) => v
            .as_str()
            .ok_or_else(|| format!("option {name} is not a string")),
    }
}

/// `{"returns": v}`.
pub fn returns(v: impl Into<Value>) -> Value {
    let v: Value = v.into();
    json!({ "returns": v })
}

/// `{"returns": v}` for Ok, `{"error": {"kind", "function"}}` for the library's own error (C-ERR-4).
pub fn outcome<T: Into<Value>>(result: Result<T, Error>) -> Value {
    match result {
        Ok(v) => returns(v),
        Err(e) => json!({ "error": { "kind": e.kind(), "function": e.function() } }),
    }
}
