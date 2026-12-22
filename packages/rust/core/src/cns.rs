//! CNS, the Brazilian health card number: 15 digits, definitive (first digit 1 or 2) or provisional
//! (7, 8 or 9) (`cns.R1`-`cns.R7`).
//!
//! ```
//! use brasil_interface::cns;
//! assert!(cns::is_valid("123456789010000"));
//! assert_eq!(cns::format("123 456 789 010 000").unwrap(), "123456789010000");
//! ```

use crate::Error;
use crate::check::digits;
use crate::error::invalid_input;
use crate::norm::bounded;

const WEIGHTS: [u32; 15] = [15, 14, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1];

/// Trim, drop the spaces, then check the characters (`cns.R2`) and the length (`cns.R1`).
fn canonical(function: &'static str, value: &str) -> Result<String, Error> {
    let s: String = bounded(value)
        .ok_or_else(|| invalid_input(function, "cns.R1"))?
        .chars()
        .filter(|c| *c != ' ')
        .collect();
    if !s.chars().all(|c| c.is_ascii_digit()) {
        return Err(invalid_input(function, "cns.R2"));
    }
    if s.len() == WEIGHTS.len() {
        Ok(s)
    } else {
        Err(invalid_input(function, "cns.R1"))
    }
}

/// The weighted sum of the first `n` digits, weights 15 down to 1 (R4, R7).
fn weighted(d: &[u32], n: usize) -> u32 {
    d.iter().zip(WEIGHTS).take(n).map(|(x, w)| x * w).sum()
}

/// A definitive number: the check digit, or the R5 case where the remainder is 1 (R4 to R6).
fn definitive_ok(s: &str, d: &[u32]) -> bool {
    let total = weighted(d, 11);
    let r = total % 11;
    let (ident, dv) = if r == 1 {
        ("001", 11 - (total + 2) % 11)
    } else {
        ("000", if r == 0 { 0 } else { 11 - r })
    };
    s.get(11..14) == Some(ident) && d.get(14) == Some(&dv)
}

/// The check of R3 to R7: the first digit names the type (DEC-104).
fn checks_ok(s: &str, d: &[u32]) -> bool {
    match d.first().copied() {
        Some(1 | 2) => definitive_ok(s, d),
        Some(7..=9) => weighted(d, WEIGHTS.len()).is_multiple_of(11),
        _ => false,
    }
}

/// Whether `value` is a CNS with the right shape and check digits (`cns.R1`-`cns.R7`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    canonical("cns.isValid", value).is_ok_and(|s| checks_ok(&s, &digits(&s)))
}

/// The 15 canonical digits, with no mask (DEC-105). No check of the check digits.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is not 15 digits after
/// normalisation.
pub fn format(value: &str) -> Result<String, Error> {
    canonical("cns.format", value)
}

/// The 15-digit canonical form. No check of the check digits.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is not 15 digits after
/// normalisation.
pub fn parse(value: &str) -> Result<String, Error> {
    canonical("cns.parse", value)
}
