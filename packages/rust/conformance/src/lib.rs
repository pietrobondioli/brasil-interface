//! Eval program of `tools/conformance/PROTOCOL.md`: one JSON request per stdin line, one JSON
//! response per stdout line, for both library crates. The dispatch is the one the command line
//! uses (`brasili::generated`), so the cases check that too. `main.rs` drives the loop.

#[doc(hidden)]
pub mod generated;

use std::collections::BTreeMap;
use std::io::{self, BufRead, Write};
use std::panic::{self, AssertUnwindSafe};

use brasili::call::{self, Failure, Request as Call};
use serde::Deserialize;
use serde_json::{Map, Value, json};

#[derive(Deserialize)]
struct Request {
    #[serde(rename = "fn")]
    fn_id: String,
    #[serde(default)]
    args: Vec<Value>,
    #[serde(default = "no_options")]
    options: Value,
}

fn no_options() -> Value {
    json!({})
}

/// The spec dispatch, or a stand-in for it.
pub type Dispatch = fn(&Call) -> Result<Value, Failure>;

/// The reply to a key or a value that the library has no parameter for (C-OPT-1).
fn refused(function: &str, field: &str, rule: &str, message: &str) -> Value {
    json!({ "error": {
        "kind": "invalid_argument", "function": function, "message": message, "rule": rule, "field": field,
    } })
}

/// The reply to one request line. A panic, or a request that never reaches the library, is
/// reported as a crash (C-ERR-6) instead of killing the process. `dispatch` is injected so a test
/// can make it panic.
#[must_use]
pub fn respond_with(line: &str, dispatch: Dispatch) -> Value {
    let Ok(request) = serde_json::from_str::<Request>(line) else {
        return json!({ "crash": format!("bad request: {line}") });
    };
    let empty = Map::new();
    let options = match &request.options {
        Value::Object(options) => options,
        Value::Null => &empty,
        _ => {
            return refused(
                &request.fn_id,
                "options",
                "C-OPT-1",
                "options is not an object",
            );
        }
    };
    let call = Call {
        id: &request.fn_id,
        args: &request.args,
        options,
    };
    match panic::catch_unwind(AssertUnwindSafe(|| dispatch(&call))) {
        Ok(Ok(value)) => json!({ "returns": value }),
        Ok(Err(Failure::Request {
            function,
            message,
            field: Some(field),
            rule,
        })) => refused(&function, &field, rule, &message),
        Ok(Err(Failure::Request { message, .. })) => json!({ "crash": message }),
        Ok(Err(Failure::Unsent { message, .. })) => json!({ "refused": message }),
        Ok(Err(Failure::Library {
            kind,
            function,
            message,
            rule,
            field,
            retry_after,
        })) => {
            let fields = [
                ("kind", json!(kind)),
                ("function", json!(function)),
                ("message", json!(message)),
                ("rule", json!(rule)),
                ("field", json!(field)),
            ];
            let after = retry_after.map(|wait| ("retryAfter", json!(wait.as_secs())));
            let error: BTreeMap<&str, Value> = fields.into_iter().chain(after).collect();
            json!({ "error": error })
        }
        Err(_) => json!({ "crash": "panic" }),
    }
}

/// [`respond_with`] the real dispatch.
#[must_use]
pub fn respond(line: &str) -> Value {
    respond_with(line, call::run)
}

/// Reads requests from `input` and writes one reply line per request, flushing each.
///
/// # Errors
///
/// The first read or write error ends the loop.
pub fn serve(input: &mut dyn BufRead, output: &mut dyn Write) -> io::Result<()> {
    for line in input.lines() {
        writeln!(output, "{}", respond(&line?))?;
        output.flush()?;
    }
    Ok(())
}
