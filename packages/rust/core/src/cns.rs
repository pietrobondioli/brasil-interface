//! CNS, the Brazilian health card number: 15 digits, definitive (first digit 1 or 2) or provisional
//! (7, 8 or 9) (`cns.R1`-`cns.R7`).
//!
//! ```
//! use brasil_interface::cns;
//! assert!(cns::is_valid("123456789010000"));
//! assert_eq!(cns::format("123 456 789 010 000").unwrap(), "123456789010000");
//! ```

use crate::Error;
use crate::check::{digit_is, digits, mod11_complement, remainder, weighted};
use crate::error::invalid_input;
use crate::explain::{Outcome, Recorder, Trace};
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

/// A definitive number: the check digit, or the R5 case where the remainder is 1 (R4 to R6).
fn definitive_ok(s: &str, d: &[u32], t: &mut impl Trace) -> bool {
    let total = weighted(t, "cns.R4", 1..=11, d.get(..11).unwrap_or(d), &WEIGHTS);
    let ident = s.get(11..14);
    let (rule, dv, ident_ok) = if total % 11 == 1 {
        remainder(t, "cns.R4", total, 11);
        t.note("cns.R5", || {
            format!("a remainder of 1 adds 2 to the sum: {}", total + 2)
        });
        let dv = mod11_complement(t, "cns.R5", total + 2);
        let text = "positions 12 to 14 are 001 when the first remainder is 1";
        ("cns.R5", dv, t.rule("cns.R5", text, ident == Some("001")))
    } else {
        let dv = mod11_complement(t, "cns.R4", total);
        let text = "positions 12 to 14 are 000";
        ("cns.R4", dv, t.rule("cns.R6", text, ident == Some("000")))
    };
    digit_is(t, rule, d, 15, dv) && ident_ok
}

/// The check of R3 to R7: the first digit names the type (DEC-104).
fn checks_ok(s: &str, d: &[u32], t: &mut impl Trace) -> bool {
    match d.first().copied() {
        Some(1 | 2) => definitive_ok(s, d, t),
        Some(7..=9) => {
            let total = weighted(t, "cns.R7", 1.., d, &WEIGHTS);
            let ok = remainder(t, "cns.R7", total, 11) == 0;
            t.note("cns.R7", || {
                "a provisional number has no check digit of its own: the remainder must be 0"
                    .to_owned()
            });
            t.digit("cns.R7", [], [""; 0], ok)
        }
        _ => t.rule("cns.R3", "the first digit is 1, 2, 7, 8 or 9", false),
    }
}

/// The steps of `isValid`, for `brasili explain`.
pub(crate) fn explain(value: &str, t: &mut Recorder) -> Outcome {
    let s = canonical("cns.explain", value)?;
    let ok = checks_ok(&s, &digits(&s), t);
    Ok((s, ok))
}

/// Whether `value` is a CNS with the right shape and check digits (`cns.R1`-`cns.R7`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    canonical("cns.isValid", value).is_ok_and(|s| checks_ok(&s, &digits(&s), &mut ()))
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
