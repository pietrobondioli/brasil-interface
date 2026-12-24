//! CAEPF, the registration of a rural producer: 14 digits, shown as `XXX.XXX.XXX/XXX-XX`
//! (`caepf.R1`-`caepf.R8`). The base is a CPF, but the CPF check digits are not checked.
//!
//! ```
//! use brasil_interface::caepf;
//! assert!(caepf::is_valid("12345678900100"));
//! assert_eq!(caepf::format("12345678900100").unwrap(), "123.456.789/001-00");
//! ```

use std::iter::once;

use crate::Error;
use crate::check::{digits, remainder, ten_is_zero, weighted};
use crate::error::invalid_input;
use crate::explain::{Outcome, Recorder, Trace};
use crate::norm::{bounded, mask};

const SEPARATORS: [char; 4] = ['.', '/', '-', ' '];
const MASK: &str = "ddd.ddd.ddd/ddd-dd";
const W1: [u32; 12] = [6, 7, 8, 9, 2, 3, 4, 5, 6, 7, 8, 9];
const W2: [u32; 13] = [5, 6, 7, 8, 9, 2, 3, 4, 5, 6, 7, 8, 9];

/// Trim, drop the separators, then check the characters (`caepf.R2`) before the length
/// (`caepf.R1`). Each error names the rule that failed.
fn canonical(function: &'static str, value: &str) -> Result<String, Error> {
    let trimmed = bounded(value).ok_or_else(|| invalid_input(function, "caepf.R1"))?;
    let s: String = trimmed
        .chars()
        .filter(|c| !SEPARATORS.contains(c))
        .collect();
    if !s.bytes().all(|b| b.is_ascii_digit()) {
        return Err(invalid_input(function, "caepf.R2"));
    }
    if s.len() == 14 {
        Ok(s)
    } else {
        Err(invalid_input(function, "caepf.R1"))
    }
}

/// The two check digits (`caepf.R4`-`caepf.R6`) of the 14 digits `d`.
fn check_digits_ok(d: &[u32], t: &mut impl Trace) -> bool {
    let (base, tail) = d.split_at(12);
    let s1 = weighted(t, "caepf.R4", 1.., base, &W1);
    let r1 = remainder(t, "caepf.R4", s1, 11);
    let dv1 = ten_is_zero(t, "caepf.R4", r1);
    let with_dv1: Vec<u32> = base.iter().copied().chain([dv1]).collect();
    // The first digit is not written in the value (R6 adds 12), so its position is none.
    let s2 = weighted(t, "caepf.R5", 1..=12, &with_dv1, &W2);
    let r2 = remainder(t, "caepf.R5", s2, 11);
    let dv2 = ten_is_zero(t, "caepf.R5", r2);
    let expected = (dv1 * 10 + dv2 + 12) % 100;
    t.note("caepf.R6", || {
        format!("({dv1}{dv2} + 12) mod 100 = {expected:02}")
    });
    let ok = tail == [expected / 10, expected % 10];
    t.digit(
        "caepf.R6",
        13..=14,
        once(expected).map(|dd| format!("{dd:02}")),
        ok,
    )
}

/// The steps of `isValid`, for `brasili explain`.
pub(crate) fn explain(value: &str, t: &mut Recorder) -> Outcome {
    let s = canonical("caepf.explain", value)?;
    let ok = check_digits_ok(&digits(&s), t);
    Ok((s, ok))
}

/// Whether `value` is a CAEPF: 14 digits after normalisation, with its check digits (`caepf.R1`-`caepf.R6`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    canonical("caepf.isValid", value).is_ok_and(|s| check_digits_ok(&digits(&s), &mut ()))
}

/// Mask a CAEPF as `XXX.XXX.XXX/XXX-XX` (`caepf.R7`). Checks the shape only.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is not 14 digits after normalisation.
pub fn format(value: &str) -> Result<String, Error> {
    Ok(mask(MASK, &canonical("caepf.format", value)?))
}

/// The 14 digits without separators (`caepf.R8`). Checks the shape only.
///
/// # Errors
///
/// As [`format()`].
pub fn parse(value: &str) -> Result<String, Error> {
    canonical("caepf.parse", value)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn checks_the_check_digits() {
        for v in [
            "123.456.789/001-00",
            "526.174.938/001-58",
            " 123 456 789 001 00 ",
            "12345678900100",
            "000.000.000/006-16",
        ] {
            assert!(is_valid(v), "{v}");
        }
        for v in [
            "123.456.789/001-01",
            "12345678900101",
            "1234567890010",
            "123456789001000",
            "123456789001",
            "123_456_789_001_00",
            "１２３４５６７８９００１００",
            "",
        ] {
            assert!(!is_valid(v), "{v}");
        }
    }

    #[test]
    fn formats_and_rejects_bad_shape() {
        assert_eq!(format("12345678900100").unwrap(), "123.456.789/001-00");
        assert_eq!(
            format(" 123.456.789/001-00 ").unwrap(),
            "123.456.789/001-00"
        );
        for v in ["123456789001", "1234567890010A", ""] {
            assert_eq!(format(v).unwrap_err().kind.as_str(), "invalid_input", "{v}");
        }
        assert_eq!(parse("123.456.789/001-00").unwrap(), "12345678900100");
        assert_eq!(parse("1234567890010").unwrap_err().rule, "caepf.R1");
        assert_eq!(parse("123_456_789_001_00").unwrap_err().rule, "caepf.R2");
        assert_eq!(parse("1234567890010A").unwrap_err().rule, "caepf.R2");
        assert_eq!(parse(&"1".repeat(257)).unwrap_err().rule, "caepf.R1");
    }
}
