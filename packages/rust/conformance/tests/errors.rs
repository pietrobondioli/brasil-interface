//! The public error types have the C-ERR-4 shape, as a caller in another crate sees them. A missing
//! field, or a kind enum that is not `#[non_exhaustive]`, does not compile here: without that
//! attribute the `_` arms are unreachable, which the lints refuse.

use std::error::Error as StdError;
use std::time::Duration;

use brasil_interface::{Error, ErrorKind, cpf};
use brasil_interface_apis::{ApiError, ApiErrorKind, ibge};

const fn name(kind: ErrorKind) -> &'static str {
    match kind {
        ErrorKind::InvalidInput => "invalid_input",
        ErrorKind::InvalidCheckDigit => "invalid_check_digit",
        ErrorKind::InvalidArgument => "invalid_argument",
        ErrorKind::Unsupported => "unsupported",
        ErrorKind::OutOfRange => "out_of_range",
        _ => "a kind of a later version",
    }
}

const fn api_name(kind: ApiErrorKind) -> &'static str {
    match kind {
        ApiErrorKind::Network => "network",
        ApiErrorKind::Timeout => "timeout",
        ApiErrorKind::NotFound => "not_found",
        ApiErrorKind::RateLimited => "rate_limited",
        ApiErrorKind::Auth => "auth",
        ApiErrorKind::Upstream => "upstream",
        ApiErrorKind::InvalidArgument => "invalid_argument",
        ApiErrorKind::InvalidInput => "invalid_input",
        _ => "a kind of a later version",
    }
}

#[test]
fn the_core_error_has_the_spec_fields() {
    let error: Error = cpf::parse("x").unwrap_err();
    let Error {
        kind,
        function,
        message,
        rule,
        field,
        ..
    } = error;
    assert_eq!((name(kind), function), ("invalid_input", "cpf.parse"));
    assert_eq!((rule, field), ("cpf.R1", None));
    let shown: Box<dyn StdError> = Box::new(error);
    assert_eq!(shown.to_string(), format!("cpf.parse: {message}"));
}

#[test]
fn the_api_error_has_the_spec_fields() {
    let error: ApiError = ibge::get_cnae("x").unwrap_err();
    let ApiError {
        kind,
        function,
        message,
        rule,
        field,
        retry_after,
        ..
    } = error;
    assert_eq!(
        (api_name(kind), function),
        ("invalid_argument", "ibge.getCnae")
    );
    assert_eq!((rule, field), ("ibge.R2", Some("code")));
    assert_eq!(retry_after, None::<Duration>);
    assert_ne!(message, "");
}
