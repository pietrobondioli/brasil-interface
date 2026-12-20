//! Eval program of `tools/conformance/PROTOCOL.md`: one JSON request per stdin line, one JSON
//! response per stdout line. `main.rs` drives the loop; the dispatch is in `generated.rs`.

#[doc(hidden)]
pub mod generated;
#[doc(hidden)]
pub mod protocol;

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

/// The spec dispatch, or a stand-in for it.
pub type Dispatch = fn(&str, &[Value], &Map<String, Value>) -> Result<Value, String>;

/// The reply to one request line. Any error or panic is reported as a crash (C-ERR-6)
/// instead of killing the process. `dispatch` is injected so a test can make it panic.
#[must_use]
pub fn respond_with(line: &str, dispatch: Dispatch) -> Value {
    let attempt = panic::catch_unwind(AssertUnwindSafe(|| {
        let Ok(req) = serde_json::from_str::<Request>(line) else {
            return Err(format!("bad request: {line}"));
        };
        dispatch(&req.fn_id, &req.args, &req.options)
    }));
    match attempt {
        Ok(Ok(reply)) => reply,
        Ok(Err(crash)) => json!({ "crash": crash }),
        Err(_) => json!({ "crash": "panic" }),
    }
}

/// Reads requests from `input` and writes one reply line per request, flushing each.
///
/// # Errors
///
/// The first read or write error ends the loop.
pub fn serve(input: &mut dyn BufRead, output: &mut dyn Write) -> io::Result<()> {
    for line in input.lines() {
        writeln!(output, "{}", respond_with(&line?, generated::dispatch))?;
        output.flush()?;
    }
    Ok(())
}
