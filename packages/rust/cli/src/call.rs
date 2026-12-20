//! Helpers for the generated dispatch and for the CLI and MCP front ends. Hand-written.

use brasil_interface::Error;
use brasil_interface_apis::{ApiError, ErrorKind, ibge};
use serde_json::{Map, Value};

use crate::generated::CommandSpec;

/// Runs one spec function after checking that every option name is known to it.
pub fn invoke(
    command: &CommandSpec,
    value: &str,
    options: &Map<String, Value>,
) -> Result<Value, Error> {
    if options
        .keys()
        .any(|key| command.options.iter().all(|o| o.json != key.as_str()))
    {
        return Err(Error::InvalidArgument {
            function: command.id,
            message: "unknown option for this function",
        });
    }
    crate::generated::call(command.id, value, options)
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
#[must_use]
pub const fn bad_choice(function: &'static str) -> Error {
    Error::InvalidArgument {
        function,
        message: "option value is not one of the allowed values",
    }
}

/// A function id that is not in the table. Only a bug in the table can cause it.
#[must_use]
pub const fn unknown() -> Error {
    Error::InvalidArgument {
        function: "brasili",
        message: "unknown function",
    }
}

/// An API operation id that is not in the table.
#[must_use]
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
    args.get(name)
        .and_then(Value::as_str)
        .ok_or_else(|| ApiError {
            kind: ErrorKind::InvalidArgument,
            function,
            message: format!("missing argument {name}"),
            field: Some(name),
            retry_after: None,
        })
}

/// Records of the API clients as JSON with the spec's lowerCamel names (C-NAME-5).
/// The records are plain structs of strings and numbers, so serialising them cannot fail.
pub fn to_json<T: serde::Serialize>(value: T) -> Value {
    serde_json::to_value(value).unwrap_or_default()
}

/// The IBGE client, against `base_url` when one is given.
#[must_use]
pub fn ibge_client(base_url: Option<&str>) -> ibge::Client {
    let mut client = ibge::Client::default();
    if let Some(url) = base_url {
        url.clone_into(&mut client.base_url);
    }
    client
}

#[cfg(test)]
mod tests {
    use serde_json::json;

    use super::*;
    use crate::generated::{call, call_api};

    #[test]
    fn unknown_functions_and_api_operations_are_refused() {
        let none = Map::new();
        for id in [
            "nope.isValid",
            "cpf.nope",
            "cnpj.nope",
            "pis.nope",
            "cnh.nope",
            "voterId.nope",
            "renavam.nope",
        ] {
            let error = call(id, "", &none).expect_err(id);
            assert_eq!(
                (error.kind(), error.function()),
                ("invalid_argument", "brasili"),
                "{id}"
            );
        }
        let error = call_api("nope", None, &Map::new()).expect_err("unknown API op");
        assert_eq!(
            (error.kind, error.function),
            (ErrorKind::InvalidArgument, "brasili")
        );
    }

    #[test]
    fn options_and_arguments_are_checked_before_the_call() {
        let mut options = Map::new();
        options.insert("formatted".to_owned(), json!("yes"));
        assert!(flag("cpf.generate", &options, "formatted", false).is_err());
        assert!(flag("cpf.generate", &Map::new(), "formatted", true).is_ok_and(|v| v));
        options.insert("mode".to_owned(), json!(1));
        assert!(choice("voterId.isValid", &options, "mode").is_err());
        assert_eq!(
            choice("voterId.isValid", &Map::new(), "mode").ok(),
            Some(None)
        );
        assert!(api_arg("ibge.getMunicipality", &Map::new(), "code").is_err());
    }
}
