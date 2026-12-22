//! Text rules that more than one client uses.

use crate::{ApiError, ApiErrorKind};

const UFS: [&str; 27] = [
    "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA", "PB", "PR",
    "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO",
];

/// Whether `text` is exactly `len` ASCII digits (C-NORM-4).
pub fn is_digits(text: &str, len: usize) -> bool {
    text.len() == len && text.bytes().all(|b| b.is_ascii_digit())
}

/// Whether `text` has at most 256 code points, counted before trim (C-NORM-8).
pub fn within_cap(text: &str) -> bool {
    text.chars().count() <= 256
}

/// The canonical UF (C-NORM-9). `str::trim` strips exactly the C-NORM-2 spaces.
pub fn uf_of(function: &'static str, value: &str) -> Result<&'static str, ApiError> {
    let known = UFS
        .into_iter()
        .find(|uf| uf.eq_ignore_ascii_case(value.trim()));
    known.ok_or_else(|| {
        let message = "uf is not one of the 27 codes";
        ApiError::refused(
            ApiErrorKind::InvalidArgument,
            function,
            "uf",
            "C-NORM-9",
            message,
        )
    })
}
