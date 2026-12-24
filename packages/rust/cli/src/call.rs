//! Helpers for the generated dispatch and for everything that calls it: the command line, the MCP
//! server and the conformance eval program. Hand-written.

use std::time::Duration;

use brasil_interface::Error;
use brasil_interface_apis::ApiError;
use serde_json::{Map, Value, json};

use crate::generated::{self, COMMANDS, Kind};

/// Why a call gave no result.
#[derive(Debug)]
pub enum Failure {
    /// The library refused it, with one of its own errors.
    Library {
        kind: &'static str,
        function: &'static str,
        message: String,
        rule: &'static str,
        field: Option<&'static str>,
        /// On `rate_limited`, how long the API asked to wait.
        retry_after: Option<Duration>,
    },
    /// The request never reached the library: an unknown function or option, or a JSON value of
    /// the wrong type. `field` is the option or record field at fault, when it is one.
    Request {
        function: String,
        message: String,
        field: Option<String>,
        rule: &'static str,
    },
    /// The request cannot be sent: more or fewer arguments than the function takes, or an argument
    /// that is not text, which a `&str` cannot hold (C-NORM-1). `argument` is the index of that one.
    Unsent {
        function: String,
        message: String,
        argument: Option<usize>,
    },
}

impl Failure {
    pub fn request(function: impl Into<String>, message: impl Into<String>) -> Self {
        Self::Request {
            function: function.into(),
            message: message.into(),
            field: None,
            rule: "C-OPT-1",
        }
    }

    /// A bad request that names the option or record field at fault, and the rule it breaks.
    fn naming(function: &str, field: &str, rule: &'static str, message: String) -> Self {
        Self::Request {
            function: function.to_owned(),
            message,
            field: Some(field.to_owned()),
            rule,
        }
    }

    /// The spec kind, the function and the message. A bad request is `invalid_argument` (C-OPT-1).
    #[must_use]
    pub fn parts(&self) -> (&str, &str, &str) {
        match self {
            Self::Library {
                kind,
                function,
                message,
                ..
            } => (kind, function, message),
            Self::Request {
                function, message, ..
            }
            | Self::Unsent {
                function, message, ..
            } => ("invalid_argument", function, message),
        }
    }

    /// The rule that failed. A request the CLI refuses itself is `C-OPT-1`, except a value that is
    /// not text (`C-NORM-1`), which is the one the library gives for it.
    #[must_use]
    pub const fn rule(&self) -> &'static str {
        match self {
            Self::Library { rule, .. } | Self::Request { rule, .. } => rule,
            Self::Unsent { argument, .. } => {
                if argument.is_some() {
                    "C-NORM-1"
                } else {
                    "C-OPT-1"
                }
            }
        }
    }

    /// The argument a library error names. The options and a UF are read before a text, so a bad
    /// request never follows an argument that is not text.
    const fn field(&self) -> Option<&str> {
        match self {
            Self::Library { field, .. } => *field,
            _ => None,
        }
    }

    /// `{"error": {"kind", "function", "message", "rule"}}` (C-NAME-6, C-ERR-3).
    #[must_use]
    pub fn to_json(&self) -> Value {
        let (kind, function, message) = self.parts();
        let rule = self.rule();
        json!({ "error": { "kind": kind, "function": function, "message": message, "rule": rule } })
    }
}

impl From<Error> for Failure {
    fn from(error: Error) -> Self {
        Self::Library {
            kind: error.kind.as_str(),
            function: error.function,
            message: error.message.to_owned(),
            rule: error.rule,
            field: error.field,
            retry_after: None,
        }
    }
}

impl From<ApiError> for Failure {
    fn from(error: ApiError) -> Self {
        Self::Library {
            kind: error.kind.as_str(),
            function: error.function,
            message: error.message,
            rule: error.rule,
            field: error.field,
            retry_after: error.retry_after,
        }
    }
}

/// One call: the spec id of the function, its arguments and its options, as JSON.
pub struct Request<'a> {
    pub id: &'a str,
    pub args: &'a [Value],
    pub options: &'a Map<String, Value>,
}

/// Checks the option names and the number of arguments, then runs the call.
///
/// An argument that is not text goes as the empty text, which every function refuses, so an error of
/// an option or of another argument still comes first (C-SIG-12).
///
/// # Errors
///
/// The library's own error, [`Failure::Request`], or [`Failure::Unsent`].
pub fn run(request: &Request) -> Result<Value, Failure> {
    let command = COMMANDS
        .iter()
        .copied()
        .flatten()
        .find(|c| c.id == request.id);
    let command = command.ok_or_else(|| request.unknown())?;
    let declared = |name: &str| command.options.iter().any(|o| o.json == name);
    if let Some(name) = request.options.keys().find(|name| !declared(name)) {
        return Err(request.refuse_option(name, "C-OPT-1", "is unknown"));
    }
    if request.args.len() != command.params.len() {
        let names: Vec<&str> = command.params.iter().map(|(name, _)| *name).collect();
        return Err(request.unsent(None, format!("args must be [{}]", names.join(", "))));
    }
    send(request, command.params, &[])
}

/// Runs the call. `unsent` names the arguments that already went as the empty text.
fn send(request: &Request, params: &[(&str, Kind)], unsent: &[&str]) -> Result<Value, Failure> {
    let result = generated::call(request);
    let Err(Failure::Unsent {
        argument: Some(i), ..
    }) = result
    else {
        return result;
    };
    let sent = |(n, arg): (usize, &Value)| if n == i { json!("") } else { arg.clone() };
    let args: Vec<Value> = request.args.iter().enumerate().map(sent).collect();
    let name = params.iter().skip(i).take(1).map(|(name, _)| *name);
    let unsent: Vec<&str> = unsent.iter().copied().chain(name).collect();
    let empty = Request {
        args: &args,
        ..*request
    };
    match send(&empty, params, &unsent) {
        Err(error) if error.field().is_some_and(|f| !unsent.contains(&f)) => Err(error),
        _ => result,
    }
}

impl<'a> Request<'a> {
    fn refuse(&self, message: impl Into<String>) -> Failure {
        Failure::request(self.id, message)
    }

    fn unsent(&self, argument: Option<usize>, message: String) -> Failure {
        Failure::Unsent {
            function: self.id.to_owned(),
            message,
            argument,
        }
    }

    fn refuse_option(&self, name: &str, rule: &'static str, why: &str) -> Failure {
        Failure::naming(self.id, name, rule, format!("option {name} {why}"))
    }

    #[must_use]
    pub fn unknown(&self) -> Failure {
        self.refuse(format!("unknown function {}", self.id))
    }

    /// An enum option whose value the generated code does not know. Names the option (C-OPT-2).
    #[must_use]
    pub fn bad_choice(&self, name: &str, value: &str) -> Failure {
        self.refuse_option(name, "C-OPT-2", &format!("cannot be {value}"))
    }

    /// A string argument.
    pub fn text(&self, i: usize) -> Result<&'a str, Failure> {
        let text = self.args.get(i).and_then(Value::as_str);
        text.ok_or_else(|| {
            let message = format!("not representable: argument {i} is not a string");
            self.unsent(Some(i), message)
        })
    }

    /// An integer argument. A whole JSON float is that integer (`2.0`, `1e20`), saturated at the
    /// ends of the `i64` range. Any other value is -1, which no function takes, so the library
    /// refuses it by the argument's own rule (DEC-336).
    #[must_use]
    pub fn int(&self, i: usize) -> i64 {
        self.args.get(i).and_then(whole).unwrap_or(-1)
    }

    /// A UF argument: text, else `rule` (`C-NORM-9`, or the state domain's own `state.R5`).
    pub fn uf(&self, i: usize, rule: &'static str) -> Result<&'a str, Failure> {
        let uf = self.args.get(i).and_then(Value::as_str);
        let message = format!("argument {i} is not a string");
        uf.ok_or_else(|| Failure::naming(self.id, "uf", rule, message))
    }

    /// A UF option, `None` when absent or null. Not text gives `rule`.
    pub fn option_uf(&self, name: &str, rule: &'static str) -> Result<Option<String>, Failure> {
        self.given(name).map_or(Ok(None), |value| {
            let uf = value.as_str().map(|s| Some(s.to_owned()));
            uf.ok_or_else(|| self.refuse_option(name, rule, "is not a string"))
        })
    }

    /// The value of an option that is given: absent and null both mean not given (DEC-334).
    fn given(&self, name: &str) -> Option<&'a Value> {
        self.options.get(name).filter(|value| !value.is_null())
    }

    /// The fields of a record argument.
    pub fn record(&self, i: usize) -> Result<Fields<'a>, Failure> {
        let fields = self.args.get(i).and_then(Value::as_object);
        let fields = fields.ok_or_else(|| {
            let message = format!("argument {i} is not an object");
            Failure::naming(self.id, "fields", "pixCode.R34", message)
        })?;
        Ok(Fields {
            function: self.id,
            fields,
        })
    }

    /// A boolean option, `false` when absent.
    pub fn flag(&self, name: &str) -> Result<bool, Failure> {
        self.flag_or(name, false)
    }

    /// A boolean option, `default` when absent.
    pub fn flag_or(&self, name: &str, default: bool) -> Result<bool, Failure> {
        self.given(name).map_or(Ok(default), |value| {
            let flag = value.as_bool();
            flag.ok_or_else(|| self.refuse_option(name, "C-OPT-2", "is not a boolean"))
        })
    }

    /// An enum option as its spec string, `default` when absent. The generated code matches it.
    pub fn choice(&self, name: &str, default: &'a str) -> Result<&'a str, Failure> {
        self.given(name).map_or(Ok(default), |value| {
            let choice = value.as_str();
            choice.ok_or_else(|| self.refuse_option(name, "C-OPT-2", "is not a string"))
        })
    }

    /// A string option, `None` when absent.
    pub fn option_text(&self, name: &str) -> Result<Option<String>, Failure> {
        self.given(name).map_or(Ok(None), |value| {
            let text = value.as_str().map(|s| Some(s.to_owned()));
            text.ok_or_else(|| self.refuse_option(name, "C-OPT-2", "is not a string"))
        })
    }

    /// A time in whole seconds, `None` when absent.
    pub fn seconds(&self, name: &str) -> Result<Option<Duration>, Failure> {
        self.given(name).map_or(Ok(None), |value| {
            let seconds = value.as_u64().map(|s| Some(Duration::from_secs(s)));
            seconds.ok_or_else(|| self.refuse_option(name, "C-OPT-2", "is not a number of seconds"))
        })
    }
}

/// The integer a JSON number stands for: an integer, or a whole float, saturated to the `i64` range.
fn whole(value: &Value) -> Option<i64> {
    if let Some(int) = value.as_i64() {
        return Some(int);
    }
    let float = value.as_f64()?;
    if float.fract().abs().total_cmp(&0.0).is_ne() {
        return None;
    }
    let saturated = if float < 0.0 { i64::MIN } else { i64::MAX };
    Some(format!("{float:.0}").parse().unwrap_or(saturated))
}

/// The fields of a record argument.
pub struct Fields<'a> {
    function: &'a str,
    fields: &'a Map<String, Value>,
}

impl Fields<'_> {
    /// Refuses a field the record does not have (C-OPT-1).
    pub fn only(&self, names: &[&str]) -> Result<(), Failure> {
        let unknown = self.fields.keys().find(|k| !names.contains(&k.as_str()));
        unknown.map_or(Ok(()), |name| {
            Err(self.refuse(name, "C-OPT-1", format!("unknown field {name}")))
        })
    }

    /// A string field, `None` when it is absent or not text. The library refuses it in its order.
    pub fn required(&self, name: &str) -> Option<String> {
        self.fields
            .get(name)
            .and_then(Value::as_str)
            .map(str::to_owned)
    }

    /// A string field, `None` when it is absent or null.
    pub fn optional(&self, name: &str) -> Result<Option<String>, Failure> {
        match self.fields.get(name) {
            None | Some(Value::Null) => Ok(None),
            Some(Value::String(text)) => Ok(Some(text.clone())),
            Some(_) => {
                Err(self.refuse(name, "pixCode.R34", format!("field {name} is not a string")))
            }
        }
    }

    fn refuse(&self, name: &str, rule: &'static str, message: String) -> Failure {
        Failure::naming(self.function, name, rule, message)
    }
}

/// A command-line word as the JSON value an argument or an option takes. Text that is not of that
/// kind stays a string, which the call then refuses by name.
#[must_use]
pub fn value_of(kind: Kind, text: &str) -> Value {
    let parsed = match kind {
        Kind::Text | Kind::Flag | Kind::Unset => None,
        // A number past i64, or written 1e20, stays a number: `Request::int` reads it (DEC-336).
        Kind::Int => {
            let int = text.parse::<i64>().ok().map(Value::from);
            int.or_else(|| text.parse::<f64>().ok().map(Value::from))
        }
        Kind::Record => serde_json::from_str(text).ok(),
    };
    parsed.unwrap_or_else(|| Value::String(text.to_owned()))
}

/// The JSON array of some items. The generated dispatch calls it, so a list fits one line.
#[must_use]
pub fn array(items: impl Iterator<Item = Value>) -> Value {
    items.collect()
}

#[cfg(test)]
mod tests {
    use super::whole;
    use serde_json::json;

    #[test]
    fn a_whole_float_is_its_integer_saturated_at_the_ends() {
        assert_eq!(whole(&json!(2.0)), Some(2));
        assert_eq!(whole(&json!(-2.0)), Some(-2));
        assert_eq!(whole(&json!(1e20)), Some(i64::MAX));
        assert_eq!(whole(&json!(-1e20)), Some(i64::MIN));
        assert_eq!(whole(&json!(2.5)), None);
        assert_eq!(whole(&json!("2")), None);
    }
}
