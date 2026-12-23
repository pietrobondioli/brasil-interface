//! PIS (PASEP, NIT): 11 digits, the last one is the check digit (`pis.R1`-`pis.R9`).
//!
//! ```
//! use brasil_interface::pis;
//! assert!(pis::is_valid("120.12345.67-2"));
//! ```

use crate::check::{NOT_ALL_SAME, all_same, digit_is, digits, mod11_complement, text, weighted};
use crate::explain::{Outcome, Recorder, Trace};
use crate::norm::{Shape, Steps, canonical as normalise, mask};
use crate::{Error, random};

const SHAPE: Shape = Shape {
    separators: &['.', '-', ' '],
    alnum: false,
    lengths: &[11],
    rule: "pis.R1",
    steps: Some(Steps {
        symbol: "pis.R2",
        alphabet: "pis.R1",
        length: "pis.R1",
    }),
};
const MASK: &str = "ddd.ddddd.dd-d";

/// Options for [`generate_with`]. The default is 11 digits.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct GenerateOptions {
    /// Return the masked form `ddd.ddddd.dd-d`.
    pub formatted: bool,
}

fn canonical(function: &'static str, value: &str) -> Result<String, Error> {
    normalise(function, value, &SHAPE)
}

/// Digit 11 (`pis.R3`, `pis.R4`). Reads the first ten digits of `d`.
fn check_digit(d: &[u32], t: &mut impl Trace) -> u32 {
    let sum = weighted(t, "pis.R3", 1.., d, &[3, 2, 9, 8, 7, 6, 5, 4, 3, 2]);
    mod11_complement(t, "pis.R4", sum)
}

fn holds(d: &[u32], t: &mut impl Trace) -> bool {
    let expected = check_digit(d, t);
    let ok = digit_is(t, "pis.R5", d, 11, expected);
    t.rule("pis.R6", NOT_ALL_SAME, !all_same(d)) && ok
}

/// The steps of `isValid`, for `brasili explain`.
pub(crate) fn explain(value: &str, t: &mut Recorder) -> Outcome {
    let s = canonical("pis.explain", value)?;
    let ok = holds(&digits(&s), t);
    Ok((s, ok))
}

/// Whether `value` is a PIS with a valid check digit (`pis.R1`-`pis.R6`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    canonical("pis.isValid", value).is_ok_and(|s| holds(&digits(&s), &mut ()))
}

/// Mask a PIS (`pis.R7`). Checks the shape only.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is not 11 digits after normalisation.
pub fn format(value: &str) -> Result<String, Error> {
    Ok(mask(MASK, &canonical("pis.format", value)?))
}

/// The canonical form, 11 digits. Checks the shape only.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is not 11 digits after normalisation.
pub fn parse(value: &str) -> Result<String, Error> {
    canonical("pis.parse", value)
}

/// A random valid PIS in canonical form. Test data only (`pis.R9`).
#[must_use]
pub fn generate() -> String {
    generate_with(GenerateOptions::default())
}

/// [`generate`] with options. Test data only (`pis.R9`).
#[must_use]
pub fn generate_with(options: GenerateOptions) -> String {
    let mut d = random::digits_not_all_same(10);
    d.push(check_digit(&d, &mut ()));
    if options.formatted {
        mask(MASK, &text(&d))
    } else {
        text(&d)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::error::invalid_input;

    #[test]
    fn accepts_valid_check_digit() {
        assert!(is_valid("120.12345.67-2"));
        assert!(is_valid("12012345672"));
    }

    #[test]
    fn rejects_bad_check_digit_zeros_and_shape() {
        for v in [
            "12012345671",
            "00000000000",
            "1201234567",
            "120.12345.67-2x",
        ] {
            assert!(!is_valid(v), "{v}");
        }
    }

    #[test]
    fn formats_masks_and_generates() {
        assert_eq!(format("12012345672").unwrap(), "120.12345.67-2");
        assert_eq!(
            format("1201234567"),
            Err(invalid_input("pis.format", "pis.R1"))
        );
        for _ in 0..200 {
            assert!(is_valid(&generate()));
            assert!(is_valid(&generate_with(GenerateOptions {
                formatted: true
            })));
        }
    }
}
