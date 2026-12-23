//! CNM, the Código Nacional de Matrícula of a property: 16 digits shown `CCCCCC.L.NNNNNNN-DD`
//! (`certidao.R1`-`certidao.R9`).
//!
//! ```
//! use brasil_interface::certidao;
//! assert_eq!(certidao::format("1234562000000188").unwrap(), "123456.2.0000001-88");
//! assert_eq!(certidao::get_info("123456.2.0000001-88").unwrap().book, "2");
//! ```

use std::iter::once;

use crate::Error;
use crate::check::mod97_pair;
use crate::error::{bad_check_digit, invalid_input};
use crate::explain::{Outcome, Recorder, Trace};
use crate::norm::{bounded, mask};

const MASK: &str = "dddddd.d.ddddddd-dd";

/// Result of [`get_info`] (`certidao.R8`): the four text fields of a CNM.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CertidaoInfo {
    /// The first six digits, the CNS.
    pub cns: String,
    /// The seventh digit, the book: `2` or `3`.
    pub book: String,
    /// Digits 8 to 14, the number.
    pub number: String,
    /// The last two digits, DD.
    pub check_digits: String,
}

/// The 16 digits of `value` when, trimmed, it is exactly the masked form, separators in their
/// places (DEC-292). Any other value is returned as it is, so a separator elsewhere still fails.
fn unmask(value: &str) -> String {
    let Some(trimmed) = bounded(value) else {
        return value.to_string();
    };
    let chars: Vec<char> = trimmed.chars().collect();
    let fits = chars.len() == MASK.len()
        && chars
            .iter()
            .zip(MASK.chars())
            .all(|(c, m)| m == 'd' || *c == m);
    if !fits {
        return value.to_string();
    }
    chars
        .iter()
        .zip(MASK.chars())
        .filter(|(_, m)| *m == 'd')
        .map(|(c, _)| *c)
        .collect()
}

/// The 16 digits, with the book checked (`certidao.R3`). The value is unmasked and trimmed, then
/// its characters are checked (`certidao.R2` for a symbol), then its shape (`certidao.R1`).
fn canonical(function: &'static str, value: &str) -> Result<String, Error> {
    let unmasked = unmask(value);
    let trimmed = bounded(&unmasked).ok_or_else(|| invalid_input(function, "certidao.R1"))?;
    if trimmed.chars().any(|c| !c.is_alphanumeric()) {
        return Err(invalid_input(function, "certidao.R2"));
    }
    if trimmed.len() != 16 || !trimmed.bytes().all(|b| b.is_ascii_digit()) {
        return Err(invalid_input(function, "certidao.R1"));
    }
    if !matches!(trimmed.as_bytes().get(6), Some(b'2' | b'3')) {
        return Err(invalid_input(function, "certidao.R3"));
    }
    Ok(trimmed.to_string())
}

/// Whether the last two digits of `s` are the check digits of the first 14: `98 - (N * 100) mod 97`,
/// two digits (`certidao.R4`).
fn holds(s: &str, t: &mut impl Trace) -> bool {
    let (head, check) = s.split_at(14);
    let digits = head.chars().filter_map(|c| c.to_digit(10));
    let expected = mod97_pair(t, "certidao.R4", (1..).zip(digits));
    let ok = check.parse() == Ok(expected);
    let accepted = once(expected).map(|dd| format!("{dd:02}"));
    t.digit("certidao.R4", 15..=16, accepted, ok)
}

/// Mask a CNM as `CCCCCC.L.NNNNNNN-DD` (`certidao.R6`). Checks the shape and the book, not the check
/// digits.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) for a wrong shape (`certidao.R1`,
/// `R2`) or a book other than 2 or 3 (`certidao.R3`).
pub fn format(value: &str) -> Result<String, Error> {
    Ok(mask(MASK, &canonical("certidao.format", value)?))
}

/// The 16 digits without the mask (`certidao.R7`). Checks the shape and the book, not the check
/// digits.
///
/// # Errors
///
/// As [`format()`].
pub fn parse(value: &str) -> Result<String, Error> {
    canonical("certidao.parse", value)
}

/// The steps of the check, for `brasili explain`.
pub(crate) fn explain(value: &str, t: &mut Recorder) -> Outcome {
    let s = canonical("certidao.explain", value)?;
    let ok = holds(&s, t);
    Ok((s, ok))
}

/// The four fields of a valid CNM (`certidao.R8`).
///
/// # Errors
///
/// As [`format()`], and [`ErrorKind::InvalidCheckDigit`](crate::ErrorKind::InvalidCheckDigit) when DD is
/// not the value `certidao.R4` gives.
pub fn get_info(value: &str) -> Result<CertidaoInfo, Error> {
    let s = canonical("certidao.getInfo", value)?;
    if !holds(&s, &mut ()) {
        return Err(bad_check_digit("certidao.getInfo", "certidao.R4"));
    }
    let (cns, rest) = s.split_at(6);
    let (book, rest) = rest.split_at(1);
    let (number, check) = rest.split_at(7);
    Ok(CertidaoInfo {
        cns: cns.to_string(),
        book: book.to_string(),
        number: number.to_string(),
        check_digits: check.to_string(),
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    const CNM: &str = "1234562000000188";
    const MASKED: &str = "123456.2.0000001-88";

    #[test]
    fn format_and_parse_give_the_mask_and_the_digits() {
        assert_eq!(format(CNM).unwrap(), MASKED);
        assert_eq!(format(MASKED).unwrap(), MASKED);
        assert_eq!(parse(MASKED).unwrap(), CNM);
        assert_eq!(parse(" 1234562000000188\n").unwrap(), CNM);
    }

    #[test]
    fn get_info_gives_the_four_fields() {
        let want = CertidaoInfo {
            cns: "123456".into(),
            book: "2".into(),
            number: "0000001".into(),
            check_digits: "88".into(),
        };
        assert_eq!(get_info(MASKED).unwrap(), want);
        assert_eq!(get_info(CNM).unwrap(), want);
    }

    #[test]
    fn get_info_refuses_a_dd_that_r4_does_not_give() {
        let err = get_info("123456.2.0000001-87").unwrap_err();
        assert_eq!(err.kind.as_str(), "invalid_check_digit");
        assert_eq!(err.rule, "certidao.R4");
    }

    #[test]
    fn get_info_gives_98_not_01_when_the_remainder_is_zero() {
        assert_eq!(
            get_info("970000.2.0000042-01").unwrap_err().rule,
            "certidao.R4"
        );
        assert_eq!(get_info("970000.2.0000042-98").unwrap().check_digits, "98");
    }

    #[test]
    fn format_and_parse_do_not_check_the_check_digits() {
        assert_eq!(
            format("123456.2.0000001-87").unwrap(),
            "123456.2.0000001-87"
        );
        assert_eq!(parse("123456.2.0000001-87").unwrap(), "1234562000000187");
    }

    #[test]
    fn a_separator_in_another_place_is_r2() {
        for v in [
            "1234.56.2000000188",
            "123456/2/0000001-88",
            "123456.2.0000001 88",
            "123456.2.000001-88",
        ] {
            assert_eq!(format(v).unwrap_err().rule, "certidao.R2", "{v}");
        }
    }

    #[test]
    fn a_book_other_than_2_or_3_is_r3_and_shape_comes_first() {
        assert_eq!(
            parse("123456.4.0000001-88").unwrap_err().rule,
            "certidao.R3"
        );
        assert_eq!(
            get_info("123456.4.0000001-87").unwrap_err().kind.as_str(),
            "invalid_input"
        );
    }

    #[test]
    fn letters_length_and_the_cap_are_r1() {
        for v in ["", "1234562", "12345620000001AB", "12345620000001٨٨"] {
            assert_eq!(parse(v).unwrap_err().rule, "certidao.R1", "{v}");
        }
        assert_eq!(parse(&"1".repeat(300)).unwrap_err().rule, "certidao.R1");
    }
}
