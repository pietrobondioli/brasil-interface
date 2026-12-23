//! PIS (PASEP, NIT): 11 digits, the last one is the check digit (`pis.R1`-`pis.R9`).
//!
//! ```
//! use brasil_interface::pis;
//! assert!(pis::is_valid("120.12345.67-2"));
//! ```

use crate::check::{all_same, digits, mod11_complement, text, weighted};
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

/// The check digit over the first ten digits (`pis.R3`, `pis.R4`).
fn check_digit(d: &[u32]) -> u32 {
    mod11_complement(weighted(d, &[3, 2, 9, 8, 7, 6, 5, 4, 3, 2]))
}

fn holds(d: &[u32]) -> bool {
    d.get(10) == Some(&check_digit(d)) && !all_same(d)
}

/// Whether `value` is a PIS with a valid check digit (`pis.R1`-`pis.R6`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    canonical("pis.isValid", value).is_ok_and(|s| holds(&digits(&s)))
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
    d.push(check_digit(&d));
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
