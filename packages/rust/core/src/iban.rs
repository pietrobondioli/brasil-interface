//! IBAN, the Brazilian form: 29 characters, starting with `BR`, with a check pair and mod 97
//! (`iban.R1`-`iban.R7`).
//!
//! ```
//! use brasil_interface::iban;
//! assert!(iban::is_valid("BR1800360305000010009795493C1"));
//! assert_eq!(iban::format("BR1800360305000010009795493C1").unwrap(), "BR18 0036 0305 0000 1000 9795 493C 1");
//! ```

use std::iter::once;

use crate::Error;
use crate::check::mod97_pair;
use crate::error::{bad_check_digit, invalid_input};
use crate::explain::{Outcome, Recorder, Trace};
use crate::norm::{bounded, mask};

const MASK: &str = "dddd dddd dddd dddd dddd dddd dddd d";
const LENGTH: usize = 29;

/// The parts of a Brazilian IBAN, as [`get_info`] returns them.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct IbanInfo {
    /// The ISPB of the bank (positions 5 to 12).
    pub ispb: String,
    /// The branch (positions 13 to 17).
    pub branch: String,
    /// The account, with its own check digit (positions 18 to 27).
    pub account: String,
    /// The account type (position 28).
    pub account_type: String,
    /// The holder (position 29).
    pub holder: String,
}

/// Trim, drop the spaces, fold ASCII letters to upper case. Empty when the value is over the cap.
fn folded(value: &str) -> Vec<char> {
    bounded(value)
        .unwrap_or_default()
        .chars()
        .filter(|c| *c != ' ')
        .map(|c| c.to_ascii_uppercase())
        .collect()
}

/// The first rule the folded value breaks, in the spec's order: the length (`iban.R1`), `BR`
/// (`iban.R2`), then each part (`iban.R3` to `iban.R9`). A character in a digit part is read as
/// the part it is in, not as a symbol.
fn wrong_part(s: &[char]) -> Option<&'static str> {
    if s.len() != LENGTH {
        return Some("iban.R1");
    }
    let all = |from: usize, to: usize, ok: fn(&char) -> bool| {
        s.get(from..to).is_some_and(|p| p.iter().all(ok))
    };
    if s.get(0..2) != Some(&['B', 'R'][..]) {
        return Some("iban.R2");
    }
    let digit = |c: &char| c.is_ascii_digit();
    let alnum = |c: &char| c.is_ascii_digit() || c.is_ascii_uppercase();
    [
        (all(2, 4, digit), "iban.R3"),
        (all(4, 12, digit), "iban.R5"),
        (all(12, 17, digit), "iban.R6"),
        (all(17, 27, digit), "iban.R7"),
        (all(27, 28, alnum), "iban.R8"),
        (all(28, 29, alnum), "iban.R9"),
    ]
    .into_iter()
    .find_map(|(ok, rule)| (!ok).then_some(rule))
}

/// Trim, drop the spaces, fold ASCII letters to upper case, then check the shape (`iban.R1`-`R9`).
fn canonical(function: &'static str, value: &str) -> Result<String, Error> {
    let s = folded(value);
    wrong_part(&s).map_or_else(
        || Ok(s.into_iter().collect()),
        |rule| Err(invalid_input(function, rule)),
    )
}

/// The check pair (positions 3 and 4) as a number. The canonical form has digits there.
fn check_pair(s: &str) -> u32 {
    s.chars()
        .skip(2)
        .take(2)
        .filter_map(|c| c.to_digit(10))
        .fold(0, |n, d| n * 10 + d)
}

/// The check pair is the one that gives remainder 1 (`iban.R4`), so it is from 02 to 98 (`iban.R3`).
/// The number is positions 5 to 29, then `BR`, a letter being worth 10 (A) to 35 (Z).
fn check_ok(s: &str, t: &mut impl Trace) -> bool {
    let values = (1..).zip(s.chars().filter_map(|c| c.to_digit(36)));
    let (country, rest) = (values.clone().take(2), values.skip(4));
    t.note("iban.R4", || {
        "BR goes to the end, and a letter counts as two digits (A = 10, Z = 35)".to_owned()
    });
    let expected = mod97_pair(t, "iban.R4", rest.chain(country));
    let pair = check_pair(s);
    let ok = pair == expected;
    t.rule(
        "iban.R3",
        "the check digits are 02 to 98",
        (2..=98).contains(&pair),
    );
    t.digit(
        "iban.R4",
        3..=4,
        once(expected).map(|dd| format!("{dd:02}")),
        ok,
    )
}

/// The characters from position `from` up to `to` (the canonical form is ASCII).
fn part(s: &str, from: usize, to: usize) -> String {
    s.chars().skip(from).take(to - from).collect()
}

/// The steps of `isValid`, for `brasili explain`.
pub(crate) fn explain(value: &str, t: &mut Recorder) -> Outcome {
    let s = canonical("iban.explain", value)?;
    let ok = check_ok(&s, t);
    Ok((s, ok))
}

/// Whether `value` is a Brazilian IBAN with the right check digits (`iban.R1`, `iban.R3`, `iban.R4`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    canonical("iban.isValid", value).is_ok_and(|s| check_ok(&s, &mut ()))
}

/// The canonical form in groups of four, separated by a space. No check of the check digits.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is malformed.
pub fn format(value: &str) -> Result<String, Error> {
    Ok(mask(MASK, &canonical("iban.format", value)?))
}

/// The 29-character canonical form. No check of the check digits.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is malformed.
pub fn parse(value: &str) -> Result<String, Error> {
    canonical("iban.parse", value)
}

/// The ISPB, branch, account, account type and holder of a valid IBAN.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) for a wrong shape, and
/// [`ErrorKind::InvalidCheckDigit`](crate::ErrorKind::InvalidCheckDigit) for a wrong check pair:
/// `iban.R3` when the pair is out of range, `iban.R4` otherwise.
pub fn get_info(value: &str) -> Result<IbanInfo, Error> {
    let s = canonical("iban.getInfo", value)?;
    if !check_ok(&s, &mut ()) {
        let rule = if (2..=98).contains(&check_pair(&s)) {
            "iban.R4"
        } else {
            "iban.R3"
        };
        return Err(bad_check_digit("iban.getInfo", rule));
    }
    Ok(IbanInfo {
        ispb: part(&s, 4, 12),
        branch: part(&s, 12, 17),
        account: part(&s, 17, 27),
        account_type: part(&s, 27, 28),
        holder: part(&s, 28, LENGTH),
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_valid_iban_passes_its_check_pair_and_is_split() {
        assert!(is_valid("BR1800360305000010009795493C1"));
        let info = get_info("BR1800360305000010009795493C1").unwrap();
        assert_eq!(info.ispb, "00360305");
        assert_eq!(info.holder, "1");
    }

    #[test]
    fn the_shape_needs_29_characters_and_br_at_the_start() {
        assert_eq!(parse("BR1").unwrap_err().rule, "iban.R1");
        assert_eq!(
            parse(&format!("AB{}", "1".repeat(27))).unwrap_err().rule,
            "iban.R1"
        );
    }

    #[test]
    fn a_letter_is_only_allowed_in_the_last_two_places() {
        assert_eq!(
            parse("BRA800360305000010009795493C1").unwrap_err().rule,
            "iban.R1"
        );
        assert!(parse("BR1800360305000010009795493C1").is_ok());
    }
}
