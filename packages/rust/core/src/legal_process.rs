//! CNJ unified process number, `NNNNNNN-DD.AAAA.J.TR.OOOO` (`legalProcess.R1`-`legalProcess.R9`).
//!
//! The two check digits (DD) are ISO 7064 MOD 97-10 over the other 18 digits (`legalProcess.R4`).
//!
//! ```
//! use brasil_interface::legal_process;
//! assert!(legal_process::is_valid("0122386-69.2025.1.00.0000"));
//! assert_eq!(
//!     legal_process::format("01223866920251000000").unwrap(),
//!     "0122386-69.2025.1.00.0000"
//! );
//! ```

use crate::check::{mod97_pair, remainder, text};
use crate::error::bad_check_digit;
use crate::explain::{Outcome, Recorder, Trace};
use crate::norm::{Shape, Steps, canonical as normalise, mask};
use crate::{Error, random};

const SHAPE: Shape = Shape {
    separators: &['-', '.', ' '],
    alnum: false,
    lengths: &[20],
    rule: "legalProcess.R1",
    steps: Some(Steps {
        symbol: "legalProcess.R2",
        alphabet: "legalProcess.R1",
        length: "legalProcess.R1",
    }),
};
const MASK: &str = "ddddddd-dd.dddd.d.dd.dddd";

/// Options for [`generate_with`]. The default is 20 digits.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct GenerateOptions {
    /// Return the masked form `NNNNNNN-DD.AAAA.J.TR.OOOO`.
    pub formatted: bool,
}

/// Result of [`get_info`] (`legalProcess.R11`). Every field is text, leading zeros kept.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct LegalProcessInfo {
    /// Positions 1-7 (`NNNNNNN`).
    pub sequence: String,
    /// Positions 8-9 (`DD`).
    pub check_digits: String,
    /// Positions 10-13 (`AAAA`).
    pub year: String,
    /// Position 14 (`J`).
    pub branch: String,
    /// Positions 15-16 (`TR`).
    pub court: String,
    /// Positions 17-20 (`OOOO`).
    pub unit: String,
}

fn canonical(function: &'static str, value: &str) -> Result<String, Error> {
    normalise(function, value, &SHAPE)
}

/// `legalProcess.R4`: with the check digits at the end, the 20 digits leave remainder 1 mod 97.
fn holds(s: &str, t: &mut impl Trace) -> bool {
    let digits = (1..).zip(s.chars().filter_map(|c| c.to_digit(10)));
    let others = digits.filter(|(at, _)| !(8..=9).contains(at));
    let written = s[7..9].parse().unwrap_or(0);
    let expected = mod97_pair(t, "legalProcess.R3", others);
    // 98 - expected is the remainder with `00` at the end, so this is the remainder with the digits.
    let r = remainder(t, "legalProcess.R4", 98 - expected + written, 97);
    let ok = r == 1;
    t.note("legalProcess.R4", || {
        format!("with {written:02} at the end the remainder is {r}; it must be 1")
    });
    // R5: a pair 97 above or below leaves the same remainder.
    let twins = [
        Some(expected),
        expected.checked_sub(97),
        Some(expected + 97),
    ];
    let accepted = twins.into_iter().flatten().filter(|dd| *dd < 100);
    t.digit(
        "legalProcess.R4",
        8..=9,
        accepted.map(|dd| format!("{dd:02}")),
        ok,
    )
}

/// The steps of `isValid`, for `brasili explain`.
pub(crate) fn explain(value: &str, t: &mut Recorder) -> Outcome {
    let s = canonical("legalProcess.explain", value)?;
    let ok = holds(&s, t);
    Ok((s, ok))
}

/// Whether `value` is a CNJ process number whose check digits pass (`legalProcess.R1`, `R2`, `R4`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    canonical("legalProcess.isValid", value).is_ok_and(|s| holds(&s, &mut ()))
}

/// Mask a process number as `NNNNNNN-DD.AAAA.J.TR.OOOO` (`legalProcess.R8`). Checks the shape
/// only, not the check digits.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) (`legalProcess.R1`) when the value is not
/// 20 digits after normalisation.
pub fn format(value: &str) -> Result<String, Error> {
    Ok(mask(MASK, &canonical("legalProcess.format", value)?))
}

/// The canonical form: 20 digits, no separators (`legalProcess.R10`). Checks the shape only.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) (`legalProcess.R1`) when the value is not 20 digits
/// after normalisation.
pub fn parse(value: &str) -> Result<String, Error> {
    canonical("legalProcess.parse", value)
}

/// The parts of a valid number (`legalProcess.R11`). Looks up no segment or court.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) (`legalProcess.R1`) for a bad shape, checked first;
/// [`ErrorKind::InvalidCheckDigit`](crate::ErrorKind::InvalidCheckDigit) (`legalProcess.R4`) when the mod 97 check
/// fails.
pub fn get_info(value: &str) -> Result<LegalProcessInfo, Error> {
    let s = canonical("legalProcess.getInfo", value)?;
    if !holds(&s, &mut ()) {
        return Err(bad_check_digit("legalProcess.getInfo", "legalProcess.R4"));
    }
    Ok(LegalProcessInfo {
        sequence: s[..7].to_owned(),
        check_digits: s[7..9].to_owned(),
        year: s[9..13].to_owned(),
        branch: s[13..14].to_owned(),
        court: s[14..16].to_owned(),
        unit: s[16..20].to_owned(),
    })
}

/// A random process number with valid check digits, canonical form. Test data only (`legalProcess.R9`).
#[must_use]
pub fn generate() -> String {
    generate_with(GenerateOptions::default())
}

/// [`generate`] with options. Test data only (`legalProcess.R9`).
#[must_use]
pub fn generate_with(options: GenerateOptions) -> String {
    let head = random::digits(7);
    let rest = random::digits(11);
    let check = mod97_pair(
        &mut (),
        "legalProcess.R3",
        (1..).zip([&head[..], &rest].concat()),
    );
    let s = format!("{}{check:02}{}", text(&head), text(&rest));
    if options.formatted { mask(MASK, &s) } else { s }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::error::invalid_input;

    const FORMAT: &str = "legalProcess.format";

    #[test]
    fn accepts_numbers_with_valid_check_digits() {
        for v in [
            "0122386-69.2025.1.00.0000",
            "7654321-75.2026.4.03.0001",
            "0000100-34.2008.9.21.0000",
            "0000100-52.2008.4.03.0000",
            "1000046-98.2025.8.26.0000",
            "1000046-01.2025.8.26.0000",
            "0000073-01.2025.8.26.0000",
            "0000086-00.2025.8.26.0000",
            "0000060-99.2025.8.26.0000",
            "01223866920251000000",
            " 0122386-69.2025.1.00.0000 ",
        ] {
            assert!(is_valid(v), "{v}");
        }
    }

    #[test]
    fn rejects_wrong_check_digits_separators_and_shape() {
        let too_long = "0".repeat(257);
        for v in [
            "0000100-15.2008.4.03.0000",
            "0122386-00.2025.1.00.0000",
            "0122386/69.2025.1.00.0000",
            "0122386-69.2025.1.00.000",
            "0122386-69.2025.1.0A.0000",
            "０１２２３８６-６９.2025.1.00.0000",
            "",
            too_long.as_str(),
        ] {
            assert!(!is_valid(v), "{v}");
        }
    }

    #[test]
    fn format_masks_and_names_the_shape_rule() {
        assert_eq!(
            format("01223866920251000000").unwrap(),
            "0122386-69.2025.1.00.0000"
        );
        assert_eq!(
            format("00001001520084030000").unwrap(),
            "0000100-15.2008.4.03.0000"
        );
        let r1 = Err(invalid_input(FORMAT, "legalProcess.R1"));
        assert_eq!(format("0122386-69.2025.1.00.000"), r1);
        assert_eq!(
            format("0122386/69.2025.1.00.0000"),
            Err(invalid_input(FORMAT, "legalProcess.R2"))
        );
        assert_eq!(format(""), r1);
    }

    #[test]
    fn parse_gives_the_twenty_digits_and_checks_the_shape_only() {
        assert_eq!(
            parse("0122386-69.2025.1.00.0000").unwrap(),
            "01223866920251000000"
        );
        assert_eq!(
            parse("0122386-00.2025.1.00.0000").unwrap(),
            "01223860020251000000"
        );
        assert_eq!(
            parse("0122386/69.2025.1.00.0000"),
            Err(invalid_input("legalProcess.parse", "legalProcess.R2"))
        );
    }

    #[test]
    fn get_info_splits_the_number_keeping_leading_zeros() {
        assert_eq!(
            get_info("0000100-34.2008.9.21.0000"),
            Ok(LegalProcessInfo {
                sequence: "0000100".into(),
                check_digits: "34".into(),
                year: "2008".into(),
                branch: "9".into(),
                court: "21".into(),
                unit: "0000".into(),
            })
        );
    }

    #[test]
    fn get_info_names_r4_and_checks_the_shape_first() {
        assert_eq!(
            get_info("0122386-00.2025.1.00.0000"),
            Err(bad_check_digit("legalProcess.getInfo", "legalProcess.R4"))
        );
        assert_eq!(
            get_info("0122386-69.2025.1.00.000"),
            Err(invalid_input("legalProcess.getInfo", "legalProcess.R1"))
        );
    }

    #[test]
    fn generated_numbers_pass_the_check() {
        for _ in 0..200 {
            let canonical = generate();
            assert!(is_valid(&canonical));
            assert_eq!(canonical.len(), 20);
            let formatted = generate_with(GenerateOptions { formatted: true });
            assert!(is_valid(&formatted));
            assert_eq!(formatted.len(), 25);
        }
    }

    #[test]
    fn the_twin_pair_is_accepted_below_100_only() {
        // The check pair is 02, so 99 is its twin; the pair is 03, so 100 is not a pair.
        for (value, pair, twins) in [
            ("19902870221010243768", "02", vec!["02", "99"]),
            ("25959200352337970128", "03", vec!["03"]),
        ] {
            let mut recorder = Recorder::default();
            assert!(explain(value, &mut recorder).unwrap().1, "{value}");
            let check = recorder
                .checks
                .iter()
                .find(|check| check.rule == "legalProcess.R4")
                .unwrap();
            assert_eq!(check.accepted, twins, "{pair}");
        }
    }
}
