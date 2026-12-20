//! Eval program of `tools/conformance/PROTOCOL.md`: one JSON request per stdin
//! line, one JSON response per stdout line. The dispatch is in `generated.rs`.

mod generated;
mod protocol;

use std::io::{self, BufRead, Write};
use std::panic::{self, AssertUnwindSafe};

use serde::Deserialize;
use serde_json::{Map, Value, json};

#[derive(Deserialize)]
struct Request {
    #[serde(rename = "fn")]
    fn_id: String,
    #[serde(default)]
    args: Vec<Value>,
    #[serde(default)]
    options: Map<String, Value>,
}

/// Any panic is reported as a crash (C-ERR-6) instead of killing the process.
fn respond(line: &str) -> Value {
    let attempt = panic::catch_unwind(AssertUnwindSafe(|| {
        let Ok(req) = serde_json::from_str::<Request>(line) else {
            return Err(format!("bad request: {line}"));
        };
        generated::dispatch(&req.fn_id, &req.args, &req.options)
    }));
    match attempt {
        Ok(Ok(reply)) => reply,
        Ok(Err(crash)) => json!({ "crash": crash }),
        Err(_) => json!({ "crash": "panic" }),
    }
}

fn main() -> io::Result<()> {
    let stdin = io::stdin();
    let mut stdout = io::stdout().lock();
    for line in stdin.lock().lines() {
        writeln!(stdout, "{}", respond(&line?))?;
        stdout.flush()?;
    }
    Ok(())
}
