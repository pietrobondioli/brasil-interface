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
            } => ("invalid_argument", function, message),
        }
    }

    /// `{"error": {"kind", "function", "message"}}` (C-NAME-6).
    #[must_use]
    pub fn to_json(&self) -> Value {
        let (kind, function, message) = self.parts();
        json!({ "error": { "kind": kind, "function": function, "message": message } })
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
/// # Errors
///
/// The library's own error, or [`Failure::Request`].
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
        return Err(request.refuse(format!("args must be [{}]", names.join(", "))));
    }
    generated::call(request)
}

impl<'a> Request<'a> {
    fn refuse(&self, message: impl Into<String>) -> Failure {
        Failure::request(self.id, message)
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
        text.ok_or_else(|| self.refuse(format!("argument {i} is not a string")))
    }

    /// An integer argument. `-0` is 0. A whole number past i64 takes the nearest bound, so the library
    /// gives the kind it gives other languages: `out_of_range` for a count, invalid for a year.
    pub fn int(&self, i: usize) -> Result<i64, Failure> {
        let value = self.args.get(i);
        if let Some(int) = value.and_then(Value::as_i64) {
            return Ok(int);
        }
        if let Some(f) = value.and_then(Value::as_f64) {
            if f == 0.0 && f.is_sign_negative() {
                return Ok(0);
            }
            if f >= 9_223_372_036_854_775_808.0 {
                return Ok(i64::MAX);
            }
            if f <= -9_223_372_036_854_775_808.0 {
                return Ok(i64::MIN);
            }
        }
        Err(self.refuse(format!("argument {i} is not an integer")))
    }

    /// The fields of a record argument.
    pub fn record(&self, i: usize) -> Result<Fields<'a>, Failure> {
        let fields = self.args.get(i).and_then(Value::as_object);
        let fields = fields.ok_or_else(|| self.refuse(format!("argument {i} is not an object")))?;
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
        self.options.get(name).map_or(Ok(default), |value| {
            let flag = value.as_bool();
            flag.ok_or_else(|| self.refuse_option(name, "C-OPT-2", "is not a boolean"))
        })
    }

    /// An enum option as its spec string, `default` when absent. The generated code matches it.
    pub fn choice(&self, name: &str, default: &'a str) -> Result<&'a str, Failure> {
        self.options.get(name).map_or(Ok(default), |value| {
            let choice = value.as_str();
            choice.ok_or_else(|| self.refuse_option(name, "C-OPT-2", "is not a string"))
        })
    }

    /// A string option, `None` when absent.
    pub fn option_text(&self, name: &str) -> Result<Option<String>, Failure> {
        self.options.get(name).map_or(Ok(None), |value| {
            let text = value.as_str().map(|s| Some(s.to_owned()));
            text.ok_or_else(|| self.refuse_option(name, "C-OPT-2", "is not a string"))
        })
    }

    /// A time in whole seconds, `None` when absent.
    pub fn seconds(&self, name: &str) -> Result<Option<Duration>, Failure> {
        self.options.get(name).map_or(Ok(None), |value| {
            let seconds = value.as_u64().map(|s| Some(Duration::from_secs(s)));
            seconds.ok_or_else(|| self.refuse_option(name, "C-OPT-2", "is not a number of seconds"))
        })
    }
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

    /// A string field.
    pub fn required(&self, name: &str) -> Result<String, Failure> {
        let text = self.optional(name)?;
        text.ok_or_else(|| self.refuse(name, "pixCode.R34", format!("missing field {name}")))
    }

    /// A string field, `None` when it is absent or null.
    pub fn optional(&self, name: &str) -> Result<Option<String>, Failure> {
        match self.fields.get(name) {
            None | Some(Value::Null) => Ok(None),
            Some(Value::String(text)) => Ok(Some(text.clone())),
            Some(_) => Err(self.refuse(name, "C-OPT-2", format!("field {name} is not a string"))),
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
        Kind::Int => text.parse::<i64>().ok().map(Value::from),
        Kind::Record => serde_json::from_str(text).ok(),
    };
    parsed.unwrap_or_else(|| Value::String(text.to_owned()))
}

/// The JSON array of some items. The generated dispatch calls it, so a list fits one line.
#[must_use]
pub fn array(items: impl Iterator<Item = Value>) -> Value {
    items.collect()
}
