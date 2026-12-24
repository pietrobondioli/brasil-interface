//! ISBN-13: 13 digits with the 978 or 979 prefix and a check digit (`isbn.R1`-`isbn.R5`). ISBN-10 is
//! out (DEC-115).
//!
//! ```
//! use brasil_interface::isbn;
//! assert!(isbn::is_valid("978-0-306-40615-7"));
//! assert_eq!(isbn::format("978-0-306-40615-7").unwrap(), "9780306406157");
//! ```

use crate::Error;
use crate::check::{digit_is, digits, mod10_complement, weighted};
use crate::error::{bad_check_digit, invalid_input};
use crate::explain::{Outcome, Recorder, Trace};
use crate::norm::{bounded, canonical};

const SEPARATORS: [char; 2] = ['-', ' '];
const LENGTHS: [usize; 1] = [13];
const WEIGHTS: [u32; 12] = [1, 3, 1, 3, 1, 3, 1, 3, 1, 3, 1, 3];

/// The parts of an ISBN-13, as [`get_info`] returns them.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct IsbnInfo {
    /// The canonical 13 digits (`isbn.R8`).
    pub canonical: String,
    /// `978` or `979` (`isbn.R3`, `isbn.R8`).
    pub prefix: String,
    /// The check digit, as text (`isbn.R8`).
    pub check_digit: String,
}

/// Whether the prefix is 978 or 979 (`isbn.R3`).
fn prefix_ok(s: &str) -> bool {
    s.starts_with("978") || s.starts_with("979")
}

/// Whether the 13th digit is the check digit: the first 12 weighted 1 and 3 alternately from the
/// left, then `(10 - S mod 10) mod 10` (`isbn.R4`). `weighted` stops at the 12 weights.
fn check_ok(d: &[u32], t: &mut impl Trace) -> bool {
    let sum = weighted(t, "isbn.R4", 1.., d, &WEIGHTS);
    let expected = mod10_complement(t, "isbn.R4", sum);
    digit_is(t, "isbn.R4", d, 13, expected)
}

/// The steps of `isValid`, for `brasili explain`.
pub(crate) fn explain(value: &str, t: &mut Recorder) -> Outcome {
    let s = checked("isbn.explain", value)?;
    let ok = check_ok(&digits(&s), t);
    Ok((s, ok))
}

/// Whether `value` is an ISBN-13 with a prefix of 978 or 979 and the right check digit
/// (`isbn.R1` to `isbn.R4`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    canonical(
        "isbn.isValid",
        value,
        &SEPARATORS,
        false,
        &LENGTHS,
        "isbn.R1",
    )
    .is_ok_and(|s| prefix_ok(&s) && check_ok(&digits(&s), &mut ()))
}

/// The 13 digits with no separators. Checks the prefix (`isbn.R3`), not the check digit.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is not 13 digits after
/// normalisation, or its prefix is not 978 or 979 (`isbn.R3`).
pub fn format(value: &str) -> Result<String, Error> {
    checked("isbn.format", value)
}

/// The 13-digit canonical form. Checks the prefix (`isbn.R3`), not the check digit.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is not 13 digits after
/// normalisation, or its prefix is not 978 or 979.
pub fn parse(value: &str) -> Result<String, Error> {
    checked("isbn.parse", value)
}

/// The canonical digits, or `invalid_input` for a wrong shape (`isbn.R1`, `isbn.R2`) or a prefix
/// other than 978 or 979 (`isbn.R3`).
fn checked(function: &'static str, value: &str) -> Result<String, Error> {
    let s = shaped(function, value)?;
    if prefix_ok(&s) {
        Ok(s)
    } else {
        Err(invalid_input(function, "isbn.R3"))
    }
}

/// The canonical digits. A character that is neither a digit nor a separator breaks `isbn.R2`; the
/// length or a value over the cap breaks `isbn.R1`.
fn shaped(function: &'static str, value: &str) -> Result<String, Error> {
    let other = bounded(value).is_some_and(|t| {
        t.chars()
            .any(|c| !SEPARATORS.contains(&c) && !c.is_ascii_digit())
    });
    let rule = if other { "isbn.R2" } else { "isbn.R1" };
    canonical(function, value, &SEPARATORS, false, &LENGTHS, rule)
}

/// The canonical form, prefix and check digit of a valid ISBN-13.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) for a wrong shape or a prefix other
/// than 978 or 979 (`isbn.R3`), and [`ErrorKind::InvalidCheckDigit`](crate::ErrorKind::InvalidCheckDigit)
/// for a wrong check digit (`isbn.R4`).
pub fn get_info(value: &str) -> Result<IsbnInfo, Error> {
    let s = shaped("isbn.getInfo", value)?;
    if !prefix_ok(&s) {
        return Err(invalid_input("isbn.getInfo", "isbn.R3"));
    }
    if !check_ok(&digits(&s), &mut ()) {
        return Err(bad_check_digit("isbn.getInfo", "isbn.R4"));
    }
    Ok(IsbnInfo {
        prefix: s.chars().take(3).collect(),
        check_digit: s.chars().skip(12).collect(),
        canonical: s,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_wrong_length_is_r1_and_a_letter_is_r2() {
        assert_eq!(parse("978-1").unwrap_err().rule, "isbn.R1");
        assert_eq!(parse("9781").unwrap_err().rule, "isbn.R1");
        assert_eq!(parse("978X").unwrap_err().rule, "isbn.R2");
        assert_eq!(parse("978-1X").unwrap_err().rule, "isbn.R2");
    }
}
