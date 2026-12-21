//! State registration (inscrição estadual), SP only so far (`ie.R1`-`ie.R9`).
//!
//! Every function takes the UF. A UF with no written rules gives [`ErrorKind::Unsupported`](crate::ErrorKind::Unsupported), whatever
//! the value.
//!
//! ```
//! use brasil_interface::ie;
//! assert_eq!(ie::is_valid("110.042.490.114", "SP"), Ok(true));
//! assert_eq!(ie::format("P011004243002", "sp").unwrap(), "P-01100424.3/002");
//! assert_eq!(ie::is_valid("110.042.490.114", "MG").unwrap_err().kind.as_str(), "unsupported");
//! ```

use crate::check::{digits, weighted};
use crate::error::{invalid_input, unsupported};
use crate::norm::{all_digits, canonical, mask};
use crate::uf;
use crate::{Error, ErrorKind};

const SEPARATORS: [char; 4] = ['.', '-', '/', ' '];
const LENGTHS: [usize; 2] = [12, 13];

/// How strictly the variants are read. For SP both modes give the same answer (`ie.R8`).
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub enum Mode {
    /// Every variant in circulation.
    #[default]
    Permissive,
    /// Only the variants issued today.
    Strict,
}

/// Options for [`is_valid_with`]. The default is [`Mode::Permissive`].
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct IsValidOptions {
    /// The variant mode.
    pub mode: Mode,
}

/// The canonical SP registration: 12 digits, or `P` and 12 digits (`ie.R2`).
fn normalise(function: &'static str, value: &str, uf: &str) -> Result<String, Error> {
    // The UF comes before the value (C-SIG-12).
    if uf::canonical(function, uf)? != "SP" {
        return Err(unsupported(function, "only SP has rules"));
    }
    let s = canonical(function, value, &SEPARATORS, true, &LENGTHS)?;
    let number = s.strip_prefix('P').unwrap_or(&s);
    if number.len() == 12 && all_digits(number) {
        Ok(s)
    } else {
        Err(invalid_input(function))
    }
}

/// The last digit of the sum mod 11 equals the digit at `target` (`ie.R3`-`ie.R5`).
fn digit_ok(d: &[u32], weights: &[u32], target: usize) -> bool {
    d.get(target) == Some(&(weighted(d, weights) % 11 % 10))
}

/// Whether `value` is a state registration of `uf` with valid check digits (`ie.R2`-`ie.R5`).
///
/// # Errors
///
/// [`ErrorKind::InvalidArgument`](crate::ErrorKind::InvalidArgument) when `uf` is not one of the 27 codes; [`ErrorKind::Unsupported`](crate::ErrorKind::Unsupported) when its
/// rules are not written yet. A bad value is not an error: it gives `false`.
pub fn is_valid(value: &str, uf: &str) -> Result<bool, Error> {
    is_valid_with(value, uf, IsValidOptions::default())
}

/// [`is_valid`] with options.
///
/// # Errors
///
/// As [`is_valid`].
pub fn is_valid_with(value: &str, uf: &str, options: IsValidOptions) -> Result<bool, Error> {
    // Both SP variants are current, so the modes do not differ (R8).
    let IsValidOptions { mode: _ } = options;
    let s = match normalise("ie.isValid", value, uf) {
        Ok(s) => s,
        Err(error) if error.kind == ErrorKind::InvalidInput => return Ok(false),
        Err(error) => return Err(error),
    };
    // `digits` drops the `P`, so both forms have their first check digit at position 9.
    let d = digits(&s);
    let first = digit_ok(&d, &[1, 3, 4, 5, 6, 7, 8, 10], 8);
    let rural = s.starts_with('P');
    Ok(first && (rural || digit_ok(&d, &[3, 2, 10, 9, 8, 7, 6, 5, 4, 3, 2], 11)))
}

/// The display form: `110.042.490.114` or `P-01100424.3/002`. Checks the shape only (`ie.R7`).
///
/// # Errors
///
/// [`ErrorKind::InvalidArgument`](crate::ErrorKind::InvalidArgument) and [`ErrorKind::Unsupported`](crate::ErrorKind::Unsupported) for the UF, as [`is_valid`];
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value has another shape.
pub fn format(value: &str, uf: &str) -> Result<String, Error> {
    let s = normalise("ie.format", value, uf)?;
    let pattern = if s.starts_with('P') {
        "d-dddddddd.d/ddd"
    } else {
        "ddd.ddd.ddd.ddd"
    };
    Ok(mask(pattern, &s))
}

/// The canonical form, without separators. Checks the shape only (`ie.R6`).
///
/// # Errors
///
/// As [`format`].
pub fn parse(value: &str, uf: &str) -> Result<String, Error> {
    normalise("ie.parse", value, uf)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn both_modes_accept_both_forms() {
        for mode in [Mode::Permissive, Mode::Strict] {
            for v in ["110.042.490.114", "p-01100424.3/002"] {
                assert_eq!(is_valid_with(v, "SP", IsValidOptions { mode }), Ok(true));
            }
        }
    }

    #[test]
    fn the_uf_is_checked_before_the_value() {
        assert_eq!(
            is_valid("", "XX").unwrap_err().kind.as_str(),
            "invalid_argument"
        );
        assert_eq!(parse("", "MG").unwrap_err().kind.as_str(), "unsupported");
        assert_eq!(is_valid("", "SP"), Ok(false));
        assert_eq!(parse("PP1004243002", "SP"), Err(invalid_input("ie.parse")));
    }
}
