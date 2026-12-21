//! The one error type of this package (C-ERR-4).

use std::fmt;

/// Why a function refused its input. [`Error::kind`] is the spec kind (C-ERR-1).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Error {
    /// Wrong length, characters or shape after normalisation.
    InvalidInput {
        /// Spec id of the function, e.g. `cpf.format`.
        function: &'static str,
        /// English message for humans.
        message: &'static str,
    },
    /// Shape is right, check digits are wrong (`get_info` only).
    InvalidCheckDigit {
        /// Spec id of the function, e.g. `cpf.getInfo`.
        function: &'static str,
        /// English message for humans.
        message: &'static str,
    },
    /// A parameter other than the value is wrong.
    InvalidArgument {
        /// Spec id of the function.
        function: &'static str,
        /// English message for humans.
        message: &'static str,
    },
    /// Well-formed input the library has no rule or data for, on purpose.
    Unsupported {
        /// Spec id of the function.
        function: &'static str,
        /// English message for humans.
        message: &'static str,
    },
    /// A numeric or date value is outside the supported range.
    OutOfRange {
        /// Spec id of the function.
        function: &'static str,
        /// English message for humans.
        message: &'static str,
    },
}

impl Error {
    /// The spec kind, e.g. `invalid_input`.
    #[must_use]
    pub const fn kind(&self) -> &'static str {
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
    pub const fn function(&self) -> &'static str {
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
    pub const fn message(&self) -> &'static str {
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
pub const fn invalid_input(function: &'static str) -> Error {
    Error::InvalidInput {
        function,
        message: "wrong length or characters",
    }
}

/// Shape is right but the check digits do not match (C-SIG-6).
pub const fn bad_check_digit(function: &'static str) -> Error {
    Error::InvalidCheckDigit {
        function,
        message: "check digits do not match",
    }
}

/// An option or an argument other than the value is wrong (C-SIG-12).
pub const fn invalid_argument(function: &'static str, message: &'static str) -> Error {
    Error::InvalidArgument { function, message }
}

/// A rule or a row on hold (C-SIG-1).
pub const fn unsupported(function: &'static str, message: &'static str) -> Error {
    Error::Unsupported { function, message }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_variant_gives_its_kind_function_message_and_display() {
        let all = [
            Error::InvalidInput {
                function: "f",
                message: "m",
            },
            Error::InvalidCheckDigit {
                function: "f",
                message: "m",
            },
            Error::InvalidArgument {
                function: "f",
                message: "m",
            },
            Error::Unsupported {
                function: "f",
                message: "m",
            },
            Error::OutOfRange {
                function: "f",
                message: "m",
            },
        ];
        let kinds: Vec<&str> = all.iter().map(Error::kind).collect();
        assert_eq!(
            kinds,
            [
                "invalid_input",
                "invalid_check_digit",
                "invalid_argument",
                "unsupported",
                "out_of_range"
            ]
        );
        for error in all {
            assert_eq!(error.function(), "f");
            assert_eq!(error.message(), "m");
            assert_eq!(error.to_string(), "f: m");
        }
    }
}
