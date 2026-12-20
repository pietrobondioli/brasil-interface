//! Helpers for the generated dispatch and for the CLI and MCP front ends. Hand-written.

use brasil_interface::Error;
use brasil_interface_apis::{ApiError, ErrorKind, ibge};
use serde_json::{Map, Value};

use crate::generated::COMMANDS;

/// Runs one spec function after checking that every option name is known to it.
pub fn invoke(id: &str, value: &str, options: &Map<String, Value>) -> Result<Value, Error> {
    let Some(command) = COMMANDS.iter().find(|c| c.id == id) else {
        return Err(unknown());
    };
    if options
        .keys()
        .any(|key| command.options.iter().all(|o| o.json != key.as_str()))
    {
        return Err(Error::InvalidArgument {
            function: command.id,
            message: "unknown option for this function",
        });
    }
    crate::generated::call(id, value, options)
}

/// A boolean option, or `default` when it is absent.
pub fn flag(
    function: &'static str,
    options: &Map<String, Value>,
    name: &str,
    default: bool,
) -> Result<bool, Error> {
    match options.get(name) {
        None => Ok(default),
        Some(Value::Bool(value)) => Ok(*value),
        Some(_) => Err(Error::InvalidArgument {
            function,
            message: "option must be true or false",
        }),
    }
}

/// A string option, or `None` when it is absent. The generated code matches the allowed values.
pub fn choice<'a>(
    function: &'static str,
    options: &'a Map<String, Value>,
    name: &str,
) -> Result<Option<&'a str>, Error> {
    match options.get(name) {
        None => Ok(None),
        Some(Value::String(value)) => Ok(Some(value.as_str())),
        Some(_) => Err(bad_choice(function)),
    }
}

/// An option value outside the allowed values (C-OPT-2).
pub fn bad_choice(function: &'static str) -> Error {
    Error::InvalidArgument {
        function,
        message: "option value is not one of the allowed values",
    }
}

/// A function id that is not in the table. Only a bug in the table can cause it.
pub fn unknown() -> Error {
    Error::InvalidArgument {
        function: "brasili",
        message: "unknown function",
    }
}

/// An API operation id that is not in the table.
pub fn unknown_api() -> ApiError {
    ApiError {
        kind: ErrorKind::InvalidArgument,
        function: "brasili",
        message: "unknown API operation".to_owned(),
        field: None,
        retry_after: None,
    }
}

/// A required string argument of an API operation.
pub fn api_arg<'a>(
    function: &'static str,
    args: &'a Map<String, Value>,
    name: &'static str,
) -> Result<&'a str, ApiError> {
    match args.get(name).and_then(Value::as_str) {
        Some(value) => Ok(value),
        None => Err(ApiError {
            kind: ErrorKind::InvalidArgument,
            function,
            message: format!("missing argument {name}"),
            field: Some(name),
            retry_after: None,
        }),
    }
}

/// Records of the API clients as JSON with the spec's lowerCamel names (C-NAME-5).
pub fn to_json<T: serde::Serialize>(value: T) -> Value {
    serde_json::to_value(value).expect("API records serialize to JSON")
}

/// The IBGE client, against `base_url` when one is given.
pub fn ibge_client(base_url: Option<&str>) -> ibge::Client {
    let mut client = ibge::Client::default();
    if let Some(url) = base_url {
        url.clone_into(&mut client.base_url);
    }
    client
}
