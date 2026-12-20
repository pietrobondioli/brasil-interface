//! The one error type of this package (C-ERR-4).

use std::fmt;

/// Why a function refused its input. [`Error::kind`] is the spec kind (C-ERR-1).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Error {
    /// Wrong length, characters or shape after normalisation.
    InvalidInput {
        function: &'static str,
        message: &'static str,
    },
    /// Shape is right, check digits are wrong (`get_info` only).
    InvalidCheckDigit {
        function: &'static str,
        message: &'static str,
    },
    /// A parameter other than the value is wrong.
    InvalidArgument {
        function: &'static str,
        message: &'static str,
    },
    /// Well-formed input the library has no rule or data for, on purpose.
    Unsupported {
        function: &'static str,
        message: &'static str,
    },
    /// A numeric or date value is outside the supported range.
    OutOfRange {
        function: &'static str,
        message: &'static str,
    },
}

impl Error {
    /// The spec kind, e.g. `invalid_input`.
    #[must_use]
    pub fn kind(&self) -> &'static str {
        match self {
            Self::InvalidInput { .. } => "invalid_input",
            Self::InvalidCheckDigit { .. } => "invalid_check_digit",
            Self::InvalidArgument { .. } => "invalid_argument",
            Self::Unsupported { .. } => "unsupported",
            Self::OutOfRange { .. } => "out_of_range",
        }
    }

    /// The spec id of the function that failed, e.g. `cpf.format`.
    #[must_use]
    pub fn function(&self) -> &'static str {
        match *self {
            Self::InvalidInput { function, .. }
            | Self::InvalidCheckDigit { function, .. }
            | Self::InvalidArgument { function, .. }
            | Self::Unsupported { function, .. }
            | Self::OutOfRange { function, .. } => function,
        }
    }

    /// English message for humans. Not part of the contract.
    #[must_use]
    pub fn message(&self) -> &'static str {
        match *self {
            Self::InvalidInput { message, .. }
            | Self::InvalidCheckDigit { message, .. }
            | Self::InvalidArgument { message, .. }
            | Self::Unsupported { message, .. }
            | Self::OutOfRange { message, .. } => message,
        }
    }
}

impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}: {}", self.function(), self.message())
    }
}

impl std::error::Error for Error {}

/// Shape check failed (C-NORM-7, C-SIG-4).
pub(crate) fn invalid_input(function: &'static str) -> Error {
    Error::InvalidInput {
        function,
        message: "wrong length or characters",
    }
}

/// Shape is right but the check digits do not match (C-SIG-6).
pub(crate) fn bad_check_digit(function: &'static str) -> Error {
    Error::InvalidCheckDigit {
        function,
        message: "check digits do not match",
    }
}
