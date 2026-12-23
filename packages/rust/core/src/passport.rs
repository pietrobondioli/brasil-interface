//! Passport number of the Brazilian booklet: two letters, then six digits, with no check digit
//! (`passport.R1`-`passport.R7`). The MRZ checksum is not checked (`passport.R4`).
//!
//! ```
//! use brasil_interface::passport;
//! assert!(passport::is_valid("fh 123456"));
//! assert_eq!(passport::parse("AB 123456").unwrap(), "AB123456");
//! ```

use crate::check::text;
use crate::error::invalid_input;
use crate::norm::bounded;
use crate::{Error, random};

/// Trim, drop the spaces, fold ASCII case, then check the length and the six digits
/// (`passport.R1`) before the two letters (`passport.R2`). The first failing rule is reported.
fn canonical(function: &'static str, value: &str) -> Result<String, Error> {
    let s: String = bounded(value)
        .ok_or_else(|| invalid_input(function, "passport.R1"))?
        .chars()
        .filter(|c| *c != ' ')
        .map(|c| c.to_ascii_uppercase())
        .collect();
    let chars: Vec<char> = s.chars().collect();
    let Some((letters, digits)) = chars.split_at_checked(2) else {
        return Err(invalid_input(function, "passport.R1"));
    };
    if digits.len() != 6 || !digits.iter().all(char::is_ascii_digit) {
        return Err(invalid_input(function, "passport.R1"));
    }
    if !letters.iter().all(char::is_ascii_uppercase) {
        return Err(invalid_input(function, "passport.R2"));
    }
    Ok(s)
}

/// Whether `value` is a passport number: two letters, then six digits (`passport.R1`, `passport.R2`,
/// `passport.R6`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    canonical("passport.isValid", value).is_ok()
}

/// The canonical 8 characters, with no spaces, in upper case (`passport.R5`).
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is not two letters
/// and six digits after normalisation.
pub fn format(value: &str) -> Result<String, Error> {
    canonical("passport.format", value)
}

/// The canonical 8 characters of a passport number (`passport.R5`).
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is not two letters
/// and six digits after normalisation.
pub fn parse(value: &str) -> Result<String, Error> {
    canonical("passport.parse", value)
}

/// Two random letters `A` to `Z`, then six random digits. Test data only (`passport.R7`).
#[must_use]
pub fn generate() -> String {
    let letters: String = (0..2).map(|_| random::upper_letter()).collect();
    format!("{letters}{}", text(&random::digits(6)))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn kind_of(result: Result<String, Error>) -> Option<crate::ErrorKind> {
        result.err().map(|error| error.kind)
    }

    #[test]
    fn checks_the_two_letters_and_six_digits() {
        for value in ["CS265436", "fh123456", " FH 123456 ", "OO000000"] {
            assert!(is_valid(value), "{value}");
        }
        let long = "A".repeat(257);
        for value in [
            "",
            "   ",
            "AB-123456",
            "FH12345",
            "FH1234567",
            "F1234567",
            "1H123456",
            "FH12345A",
            "ÉH123456",
            "FH١23456",
            long.as_str(),
        ] {
            assert!(!is_valid(value), "{value}");
        }
    }

    #[test]
    fn format_and_parse_give_the_canonical_form() {
        assert_eq!(format("fh 123456").unwrap(), "FH123456");
        assert_eq!(parse("AB 123456").unwrap(), "AB123456");
        assert_eq!(parse("ab123456").unwrap(), "AB123456");
    }

    #[test]
    fn format_and_parse_refuse_bad_shapes_with_invalid_input() {
        let long = "A".repeat(257);
        for value in ["", "FH12345", "1H123456", "FH12345A", long.as_str()] {
            assert_eq!(
                kind_of(format(value)),
                Some(crate::ErrorKind::InvalidInput),
                "{value}"
            );
            assert_eq!(
                kind_of(parse(value)),
                Some(crate::ErrorKind::InvalidInput),
                "{value}"
            );
        }
    }

    #[test]
    fn the_first_failing_rule_is_reported() {
        let rule = |value: &str| parse(value).err().map(|error| error.rule);
        assert_eq!(rule("AB-123456"), Some("passport.R1"));
        assert_eq!(rule("A-123456"), Some("passport.R2"));
        assert_eq!(rule("F\n123456"), Some("passport.R2"));
    }

    #[test]
    fn generated_numbers_are_valid() {
        for _ in 0..200 {
            let number = generate();
            assert!(is_valid(&number), "{number}");
            assert_eq!(number.len(), 8);
        }
    }
}
