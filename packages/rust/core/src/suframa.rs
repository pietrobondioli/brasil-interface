//! SUFRAMA registration: 9 digits, the last one a check digit (`suframa.R1`-`suframa.R8`).
//!
//! ```
//! use brasil_interface::suframa;
//! assert!(suframa::is_valid("200123459"));
//! assert_eq!(suframa::format("12345678").unwrap(), "012345678");
//! ```

use crate::Error;
use crate::check::{digit_is, digits, mod11_complement, text, weighted};
use crate::error::invalid_input;
use crate::explain::{Outcome, Recorder, Trace};
use crate::norm::bounded;
use crate::random;

const WEIGHTS: [u32; 8] = [9, 8, 7, 6, 5, 4, 3, 2];

/// Trim, then check the characters (`suframa.R2` for a symbol) before the shape (`suframa.R1`): 8 or 9 ASCII
/// digits. Each error names the rule that failed.
fn canonical(function: &'static str, value: &str) -> Result<String, Error> {
    let trimmed = bounded(value).ok_or_else(|| invalid_input(function, "suframa.R1"))?;
    if trimmed.chars().any(|c| !c.is_alphanumeric()) {
        return Err(invalid_input(function, "suframa.R2"));
    }
    if (8..=9).contains(&trimmed.len()) && trimmed.bytes().all(|b| b.is_ascii_digit()) {
        Ok(trimmed.to_string())
    } else {
        Err(invalid_input(function, "suframa.R1"))
    }
}

/// The 9-digit form: an 8-digit value gets one `0` on the left (`suframa.R3`).
fn nine(s: &str) -> String {
    format!("{s:0>9}")
}

/// Digit 9 (`suframa.R5`). Reads the first eight digits of `d`.
fn check_digit(d: &[u32], t: &mut impl Trace) -> u32 {
    let sum = weighted(t, "suframa.R5", 1.., d, &WEIGHTS);
    mod11_complement(t, "suframa.R5", sum)
}

fn holds(n: &str, t: &mut impl Trace) -> bool {
    let d = digits(n);
    let expected = check_digit(&d, t);
    digit_is(t, "suframa.R5", &d, 9, expected)
}

/// The steps of `isValid`, for `brasili explain`.
pub(crate) fn explain(value: &str, t: &mut Recorder) -> Outcome {
    let s = shaped("suframa.explain", value)?;
    let ok = holds(&s, t);
    Ok((s, ok))
}

/// Whether `value` is a SUFRAMA registration (`suframa.R1`-`suframa.R5`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    shaped("suframa.isValid", value).is_ok_and(|n| holds(&n, &mut ()))
}

/// The 9-digit form, or `invalid_input` naming `suframa.R4` for a `00` prefix (C-SIG-2).
fn shaped(function: &'static str, value: &str) -> Result<String, Error> {
    let n = nine(&canonical(function, value)?);
    if n.starts_with("00") {
        return Err(invalid_input(function, "suframa.R4"));
    }
    Ok(n)
}

/// The 9-digit canonical form (`suframa.R3`). Checks the shape and the `00` prefix (`suframa.R4`, `suframa.R7`).
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is not 8 or 9 ASCII digits after
/// normalisation, or starts with `00`.
pub fn format(value: &str) -> Result<String, Error> {
    shaped("suframa.format", value)
}

/// The 9-digit canonical form (`suframa.R3`). Checks the shape and the `00` prefix (`suframa.R4`, `suframa.R7`).
///
/// # Errors
///
/// As [`format()`].
pub fn parse(value: &str) -> Result<String, Error> {
    shaped("suframa.parse", value)
}

/// A random value that passes [`is_valid`] (`suframa.R8`). Test data only.
#[must_use]
pub fn generate() -> String {
    let first = 1 + random::below(99);
    let rest = text(&random::digits(6));
    let body = format!("{first:02}{rest}");
    let check = check_digit(&digits(&body), &mut ());
    format!("{body}{check}")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn checks_the_check_digit() {
        for v in [
            "200123459",
            "010234560",
            "600100235",
            "10234560",
            " 200123459\n",
        ] {
            assert!(is_valid(v), "{v}");
        }
        for v in [
            "200123450",
            "001234560",
            "12345678",
            "1234567890",
            "",
            "20.012.345-9",
            "200 123 459",
            "2001234\n59",
        ] {
            assert!(!is_valid(v), "{v}");
        }
    }

    #[test]
    fn a_value_over_the_cap_is_false() {
        let long = format!("200123459{}", " ".repeat(250));
        assert!(!is_valid(&long));
        assert_eq!(format(&long).unwrap_err().rule, "suframa.R1");
    }

    #[test]
    fn format_and_parse_give_the_nine_digit_form_and_refuse_a_zero_prefix() {
        assert_eq!(format("12345678").unwrap(), "012345678");
        assert_eq!(parse("12345678").unwrap(), "012345678");
        assert_eq!(format("200123450").unwrap(), "200123450");
        assert_eq!(format("001234560").unwrap_err().rule, "suframa.R4");
        assert_eq!(parse("001234560").unwrap_err().rule, "suframa.R4");
    }

    #[test]
    fn a_symbol_is_r2_and_a_letter_or_a_length_is_r1() {
        for v in ["20.012.345-9", "200 123 459", "2001234\n59"] {
            assert_eq!(format(v).unwrap_err().rule, "suframa.R2");
            assert_eq!(parse(v).unwrap_err().rule, "suframa.R2");
        }
        for v in ["12345678A", "1234567890", "", "١٢٣٤٥٦٧٨"] {
            assert_eq!(format(v).unwrap_err().rule, "suframa.R1");
            assert_eq!(parse(v).unwrap_err().kind.as_str(), "invalid_input");
        }
    }

    #[test]
    fn generate_is_valid_with_no_zero_prefix() {
        for _ in 0..200 {
            let v = generate();
            assert_eq!(v.len(), 9, "{v}");
            assert!(!v.starts_with("00"), "{v}");
            assert!(is_valid(&v), "{v}");
        }
    }
}
