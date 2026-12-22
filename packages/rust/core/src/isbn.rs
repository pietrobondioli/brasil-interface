//! ISBN-13: 13 digits with the 978 or 979 prefix and a check digit (`isbn.R1`-`isbn.R5`). ISBN-10 is
//! out (DEC-115).
//!
//! ```
//! use brasil_interface::isbn;
//! assert!(isbn::is_valid("978-0-306-40615-7"));
//! assert_eq!(isbn::format("978-0-306-40615-7").unwrap(), "9780306406157");
//! ```

use crate::Error;
use crate::check::{digits, weighted};
use crate::error::{bad_check_digit, invalid_input};
use crate::norm::canonical;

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
fn check_ok(d: &[u32]) -> bool {
    let check = (10 - weighted(d, &WEIGHTS) % 10) % 10;
    d.get(12) == Some(&check)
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
    .is_ok_and(|s| prefix_ok(&s) && check_ok(&digits(&s)))
}

/// The 13 digits with no separators. No check of the prefix or the check digit.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is not 13 digits after
/// normalisation.
pub fn format(value: &str) -> Result<String, Error> {
    canonical(
        "isbn.format",
        value,
        &SEPARATORS,
        false,
        &LENGTHS,
        "isbn.R1",
    )
}

/// The 13-digit canonical form. No check of the prefix or the check digit.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is not 13 digits after
/// normalisation.
pub fn parse(value: &str) -> Result<String, Error> {
    canonical("isbn.parse", value, &SEPARATORS, false, &LENGTHS, "isbn.R1")
}

/// The canonical form, prefix and check digit of a valid ISBN-13.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) for a wrong shape or a prefix other
/// than 978 or 979 (`isbn.R3`), and [`ErrorKind::InvalidCheckDigit`](crate::ErrorKind::InvalidCheckDigit)
/// for a wrong check digit (`isbn.R4`).
pub fn get_info(value: &str) -> Result<IsbnInfo, Error> {
    let s = canonical(
        "isbn.getInfo",
        value,
        &SEPARATORS,
        false,
        &LENGTHS,
        "isbn.R1",
    )?;
    if !prefix_ok(&s) {
        return Err(invalid_input("isbn.getInfo", "isbn.R3"));
    }
    if !check_ok(&digits(&s)) {
        return Err(bad_check_digit("isbn.getInfo", "isbn.R4"));
    }
    Ok(IsbnInfo {
        prefix: s.chars().take(3).collect(),
        check_digit: s.chars().skip(12).collect(),
        canonical: s,
    })
}
