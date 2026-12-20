//! CNH (driving licence): 11 digits, the last two are check digits (`cnh.R1`-`cnh.R11`).
//!
//! DV2 depends on DV1 through `dsc` (`cnh.R4`, `cnh.R5`). No display mask is
//! sourced, so [`format`] always returns [`Error::Unsupported`].
//!
//! ```
//! use brasil_interface::cnh;
//! assert!(cnh::is_valid("62472927637"));
//! ```

use crate::check::{all_same, digits, text, weighted};
use crate::norm::canonical as normalise;
use crate::{Error, random};

const SEPARATORS: [char; 1] = [' '];
const LENGTHS: [usize; 1] = [11];

fn canonical(function: &'static str, value: &str) -> Result<String, Error> {
    normalise(function, value, &SEPARATORS, false, &LENGTHS)
}

/// DV1 and DV2 from the nine base digits (`cnh.R4`, `cnh.R5`).
fn check_digits(d: &[u32]) -> (u32, u32) {
    let r1 = weighted(d, &[9, 8, 7, 6, 5, 4, 3, 2, 1]) % 11;
    let (dv1, dsc) = if r1 == 10 { (0, 2) } else { (r1, 0) };
    let r2 = weighted(d, &[1, 2, 3, 4, 5, 6, 7, 8, 9]) % 11;
    let x2 = if r2 >= dsc { r2 - dsc } else { r2 + 11 - dsc };
    (dv1, if x2 >= 10 { 0 } else { x2 })
}

fn holds(d: &[u32]) -> bool {
    let (dv1, dv2) = check_digits(d);
    matches!(d, [.., a, b] if *a == dv1 && *b == dv2) && !all_same(d)
}

/// Whether `value` is a CNH with valid check digits (`cnh.R1`-`cnh.R7`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    canonical("cnh.isValid", value).is_ok_and(|s| holds(&digits(&s)))
}

/// Always [`Error::Unsupported`]: no display mask is sourced (`cnh.R9`).
///
/// # Errors
///
/// Always [`Error::Unsupported`].
pub fn format(_value: &str) -> Result<String, Error> {
    Err(Error::Unsupported {
        function: "cnh.format",
        message: "no display mask is defined",
    })
}

/// The canonical form, 11 digits. Checks the shape only (`cnh.R10`).
///
/// # Errors
///
/// [`Error::InvalidInput`] when the value is not 11 digits after normalisation.
pub fn parse(value: &str) -> Result<String, Error> {
    canonical("cnh.parse", value)
}

/// A random valid CNH in canonical form. Test data only (`cnh.R11`).
#[must_use]
pub fn generate() -> String {
    let d = loop {
        let mut d = random::digits(9);
        let (dv1, dv2) = check_digits(&d);
        d.extend([dv1, dv2]);
        if !all_same(&d) {
            break d;
        }
    };
    text(&d)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::error::invalid_input;

    #[test]
    fn accepts_worked_examples_from_the_contract() {
        for v in [
            "62472927637",
            "54321987682",
            "98765432109",
            "01234567807",
            "32771318490",
        ] {
            assert!(is_valid(v), "{v}");
        }
    }

    #[test]
    fn rejects_bad_digits_all_same_and_shape() {
        for v in ["62472927638", "00000000000", "6247292763", "62472927637x"] {
            assert!(!is_valid(v), "{v}");
        }
    }

    #[test]
    fn format_is_unsupported_and_parse_is_canonical() {
        let err = format("62472927637").unwrap_err();
        assert_eq!(err.kind(), "unsupported");
        assert_eq!(parse("624 729 276 37").unwrap(), "62472927637");
        assert_eq!(parse("6247292763"), Err(invalid_input("cnh.parse")));
    }

    #[test]
    fn generated_values_are_valid() {
        for _ in 0..200 {
            assert!(is_valid(&generate()));
        }
    }
}
