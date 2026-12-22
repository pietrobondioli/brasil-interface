//! The one error type of this package (C-ERR-4).

use std::fmt;

/// Error kinds (C-ERR-1). A new kind can come in a later version, so a `match` needs a `_` arm.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
#[non_exhaustive]
pub enum ErrorKind {
    /// Wrong length, characters or shape after normalisation.
    InvalidInput,
    /// Shape is right, check digits are wrong (`get_info` only).
    InvalidCheckDigit,
    /// A parameter other than the value is wrong.
    InvalidArgument,
    /// Well-formed input the library has no rule or data for, on purpose.
    Unsupported,
    /// A numeric or date value is outside the supported range.
    OutOfRange,
}

impl ErrorKind {
    /// The stable kind name, as in the spec (`invalid_input`, `out_of_range`, ...).
    #[must_use]
    pub const fn as_str(self) -> &'static str {
        match self {
            Self::InvalidInput => "invalid_input",
            Self::InvalidCheckDigit => "invalid_check_digit",
            Self::InvalidArgument => "invalid_argument",
            Self::Unsupported => "unsupported",
            Self::OutOfRange => "out_of_range",
        }
    }
}

/// Why a function refused its input (C-ERR-3 fields).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
#[non_exhaustive]
pub struct Error {
    /// The kind, as in C-ERR-1.
    pub kind: ErrorKind,
    /// Spec id of the function, e.g. `cpf.format`.
    pub function: &'static str,
    /// English message for humans. Not part of the contract.
    pub message: &'static str,
    /// Id of the spec rule that failed, e.g. `cpf.R3`, or the convention id of an option or network
    /// error, e.g. `C-OPT-2`. Always set (C-ERR-3).
    pub rule: &'static str,
    /// Spec name of the bad argument, option or record field, on `InvalidArgument`.
    pub field: Option<&'static str>,
}

impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}: {}", self.function, self.message)
    }
}

impl std::error::Error for Error {}

const fn error(
    kind: ErrorKind,
    function: &'static str,
    rule: &'static str,
    message: &'static str,
) -> Error {
    Error {
        kind,
        function,
        message,
        rule,
        field: None,
    }
}

/// Shape check failed (C-NORM-7, C-SIG-4). `rule` is the shape's rule, e.g. `cpf.R1`.
pub const fn invalid_input(function: &'static str, rule: &'static str) -> Error {
    let message = "wrong length or characters";
    error(ErrorKind::InvalidInput, function, rule, message)
}

/// Shape is right but the check digits do not match (C-SIG-6). `rule` is the digit that failed.
pub const fn bad_check_digit(function: &'static str, rule: &'static str) -> Error {
    let message = "check digits do not match";
    error(ErrorKind::InvalidCheckDigit, function, rule, message)
}

/// The option, the record field or the argument other than the value named `field` is wrong
/// (C-SIG-12).
pub const fn invalid_argument(
    function: &'static str,
    field: &'static str,
    rule: &'static str,
    message: &'static str,
) -> Error {
    Error {
        field: Some(field),
        ..error(ErrorKind::InvalidArgument, function, rule, message)
    }
}

/// A rule or a row on hold (C-SIG-1).
pub const fn unsupported(
    function: &'static str,
    rule: &'static str,
    message: &'static str,
) -> Error {
    error(ErrorKind::Unsupported, function, rule, message)
}

/// A value outside the range the spec supports.
pub const fn out_of_range(
    function: &'static str,
    rule: &'static str,
    message: &'static str,
) -> Error {
    error(ErrorKind::OutOfRange, function, rule, message)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_error_has_its_kind_and_fields() {
        for (error, kind, field) in [
            (invalid_input("f", "r"), "invalid_input", None),
            (bad_check_digit("f", "r"), "invalid_check_digit", None),
            (
                invalid_argument("f", "uf", "r", "m"),
                "invalid_argument",
                Some("uf"),
            ),
            (unsupported("f", "r", "m"), "unsupported", None),
            (out_of_range("f", "r", "m"), "out_of_range", None),
        ] {
            assert_eq!(error.kind.as_str(), kind);
            assert_eq!((error.rule, error.field), ("r", field));
            assert_eq!(error.to_string(), format!("f: {}", error.message));
        }
    }
}
