//! Brazilian phone number under the Anatel numbering plan (`phone.R1`-`phone.R12`).
//!
//! A number is a 2-digit DDD and a subscriber of 8 digits (fixed) or 9 digits (mobile). A phone
//! number has no check digit, so `is_valid` checks the DDD table and the subscriber rule only.
//!
//! ```
//! use brasil_interface::phone;
//! assert!(phone::is_valid("11 99999-9999"));
//! assert_eq!(phone::format("11999999999").unwrap(), "11 99999-9999");
//! ```

use crate::check::text;
use crate::error::invalid_input;
use crate::generated_data::PHONE_AREA_CODES;
use crate::norm::{Shape, Steps, bounded, canonical as normalise, mask, trim};
use crate::{Error, random};

const SHAPE: Shape = Shape {
    separators: &['(', ')', '-', ' '],
    alnum: false,
    lengths: &[10, 11],
    rule: "phone.R1",
    steps: Some(Steps {
        symbol: "phone.R2",
        alphabet: "phone.R1",
        length: "phone.R1",
    }),
};
const MOBILE_LEN: usize = 11;
const LANDLINE_MASK: &str = "dd dddd-dddd";
const MOBILE_MASK: &str = "dd ddddd-dddd";
const DIALING_PREFIX: &str = "+55";
/// The series of CNG service numbers (`phone.R15`).
const SERVICE_SERIES: [&str; 5] = ["300", "303", "500", "800", "900"];

/// Options for [`generate_with`]. The default is 11 digits.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct GenerateOptions {
    /// Return the masked form `DD 9NNNN-NNNN`.
    pub formatted: bool,
}

/// The canonical form (`phone.R1`). A `+` is never a separator, so it names `phone.R2`.
fn canonical(function: &'static str, value: &str) -> Result<String, Error> {
    normalise(function, value, &SHAPE).map_err(|err| {
        if bounded(value).is_some_and(|b| b.contains('+')) {
            Error {
                rule: "phone.R2",
                ..err
            }
        } else {
            err
        }
    })
}

/// The DDD, the first two digits, is one of the table's codes (`phone.R3`).
fn known_ddd(s: &str) -> bool {
    let (ddd, _) = s.split_at(2);
    PHONE_AREA_CODES.iter().any(|&(code, _)| code == ddd)
}

/// The subscriber rule: 9 digits from `7` to `9` (`phone.R4`), or 8 digits from `2` to `6` (`phone.R5`).
fn subscriber_ok(s: &str) -> bool {
    let (_, subscriber) = s.split_at(2);
    if s.len() == MOBILE_LEN {
        subscriber.starts_with(['7', '8', '9'])
    } else {
        subscriber.starts_with(['2', '3', '4', '5', '6'])
    }
}

/// The canonical form of a valid number: a known DDD and a subscriber that fits its rule.
fn valid_digits(value: &str) -> Option<String> {
    canonical("phone.isValid", value)
        .ok()
        .filter(|s| known_ddd(s) && subscriber_ok(s))
}

/// Whether `value` is a phone number of the plan: a known DDD and a subscriber that fits its rule
/// (`phone.R1`-`phone.R6`, `phone.R8`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    valid_digits(value).is_some()
}

/// Whether `value` is a valid fixed number: [`is_valid`] with 10 digits (`phone.R13`).
#[must_use]
pub fn is_valid_landline(value: &str) -> bool {
    valid_digits(value).is_some_and(|s| s.len() != MOBILE_LEN)
}

/// Whether `value` is a valid mobile number: [`is_valid`] with 11 digits (`phone.R14`).
#[must_use]
pub fn is_valid_mobile(value: &str) -> bool {
    valid_digits(value).is_some_and(|s| s.len() == MOBILE_LEN)
}

/// Whether `value` is a CNG service number: 10 digits after trim and separators, in series 300,
/// 303, 500, 800 or 900 (`phone.R15`). No DDD check, and a 3-digit utility code is not one (`phone.R16`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid_service(value: &str) -> bool {
    canonical("phone.isValidService", value)
        .is_ok_and(|s| s.len() == 10 && SERVICE_SERIES.contains(&&s[..3]))
}

/// The canonical form of a value that passes the shape and the subscriber rule, without the DDD
/// check (`phone.R10`, `phone.R11`).
fn shape_ok(function: &'static str, value: &str) -> Result<String, Error> {
    let s = canonical(function, value)?;
    if !subscriber_ok(&s) {
        let rule = if s.len() == MOBILE_LEN {
            "phone.R4"
        } else {
            "phone.R5"
        };
        return Err(invalid_input(function, rule));
    }
    Ok(s)
}

/// Mask a phone number: `DD NNNN-NNNN` (fixed) or `DD NNNNN-NNNN` (mobile). Checks the shape and
/// the subscriber rule, not the DDD (`phone.R10`).
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) for a bad shape (`phone.R1`, `phone.R2`)
/// or a subscriber that breaks its rule (`phone.R4`, `phone.R5`).
pub fn format(value: &str) -> Result<String, Error> {
    let s = shape_ok("phone.format", value)?;
    let mask_pattern = if s.len() == MOBILE_LEN {
        MOBILE_MASK
    } else {
        LANDLINE_MASK
    };
    Ok(mask(mask_pattern, &s))
}

/// The canonical form (digits only, DDD and subscriber) of a value that passes the shape and
/// subscriber checks of [`format()`], without the DDD check (`phone.R11`).
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) for the same rules as [`format()`].
pub fn parse(value: &str) -> Result<String, Error> {
    shape_ok("phone.parse", value)
}

/// Remove a leading `+55` and the blanks after it (`phone.R9`). Any other value comes back trimmed
/// and unchanged.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) (`phone.R9`) for an empty value, a value over
/// 256 characters, or a value with nothing after `+55`.
pub fn remove_international_dialing_code(value: &str) -> Result<String, Error> {
    const FUNCTION: &str = "phone.removeInternationalDialingCode";
    let trimmed = bounded(value)
        .filter(|t| !t.is_empty())
        .ok_or_else(|| invalid_input(FUNCTION, "phone.R9"))?;
    let rest = trimmed.strip_prefix(DIALING_PREFIX).map_or(trimmed, trim);
    if rest.is_empty() {
        return Err(invalid_input(FUNCTION, "phone.R9"));
    }
    Ok(rest.to_owned())
}

/// A DDD from the table, each code equally likely (`phone.R12`).
fn random_ddd() -> &'static str {
    let rows = u32::try_from(PHONE_AREA_CODES.len()).unwrap_or(0);
    let row = usize::try_from(random::below(rows)).unwrap_or(0);
    PHONE_AREA_CODES.get(row).map_or("11", |&(ddd, _)| ddd)
}

/// A random valid mobile number in canonical form. Test data only (`phone.R12`).
#[must_use]
pub fn generate() -> String {
    generate_with(GenerateOptions::default())
}

/// [`generate`] with options. Test data only (`phone.R12`).
#[must_use]
pub fn generate_with(options: GenerateOptions) -> String {
    let ddd = random_ddd();
    let subscriber = text(&random::digits(8));
    let s = format!("{ddd}9{subscriber}");
    if options.formatted {
        mask(MOBILE_MASK, &s)
    } else {
        s
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const FORMAT: &str = "phone.format";
    const PARSE: &str = "phone.parse";
    const REMOVE: &str = "phone.removeInternationalDialingCode";

    #[test]
    fn accepts_numbers_of_the_plan() {
        for v in [
            "11 3333-3333",
            "11 99999-9999",
            "(11) 99999-9999",
            "12 99999-9999",
            "55 3333-3333",
            "11999999999",
            "11 22222222",
            "11 6333-3333",
            "1133333333",
        ] {
            assert!(is_valid(v), "{v}");
        }
    }

    #[test]
    fn rejects_unknown_ddd_bad_subscriber_plus_and_shape() {
        let too_long = "1".repeat(257);
        for v in [
            "10 99999-9999",
            "10998765432",
            "11 1333-3333",
            "11 7333-3333",
            "11 9999-9999",
            "11 66666-6666",
            "1199999999",
            "+5510998765432",
            "+55 11 99999-9999",
            "+1 (2)99999-9999",
            "11/3333-3333",
            "011 99999-9999",
            "119999999999",
            "1133333",
            "",
            "11 3333-333A",
            "１１ ９９９９９-９９９９",
            too_long.as_str(),
        ] {
            assert!(!is_valid(v), "{v}");
        }
    }

    #[test]
    fn format_masks_both_kinds() {
        assert_eq!(format("1133333333").unwrap(), "11 3333-3333");
        assert_eq!(format("(11) 99999-9999").unwrap(), "11 99999-9999");
        assert_eq!(format(" 11 99999-9999 ").unwrap(), "11 99999-9999");
    }

    #[test]
    fn format_names_the_failing_rule() {
        let r4 = Err(invalid_input(FORMAT, "phone.R4"));
        let r5 = Err(invalid_input(FORMAT, "phone.R5"));
        let r1 = Err(invalid_input(FORMAT, "phone.R1"));
        let r2 = Err(invalid_input(FORMAT, "phone.R2"));
        assert_eq!(format("11 66666-6666"), r4);
        assert_eq!(format("1113333333"), r5);
        assert_eq!(format("1133333"), r1);
        assert_eq!(format("+55 11 99999-9999"), r2);
        assert_eq!(format(&"1".repeat(257)), r1);
    }

    #[test]
    fn landline_and_mobile_split_by_length() {
        for v in ["1133333333", "(11) 3333-3333"] {
            assert!(is_valid_landline(v) && !is_valid_mobile(v), "{v}");
        }
        for v in ["11999999999", "(11) 99999-9999"] {
            assert!(is_valid_mobile(v) && !is_valid_landline(v), "{v}");
        }
        for v in [
            "",
            "1199999999",
            "11 55555-5555",
            "00 33333333",
            "+5511999999999",
        ] {
            assert!(!is_valid_landline(v) && !is_valid_mobile(v), "{v}");
        }
    }

    #[test]
    fn service_numbers_are_ten_digits_in_the_cng_series() {
        for v in [
            "3001234567",
            "303 123-4567",
            "(500) 123-4567",
            "8001234567",
            "900 1234567",
            "\n3001234567\n",
        ] {
            assert!(is_valid_service(v), "{v}");
        }
        for v in [
            "",
            "300123456",
            "30012345678",
            "03001234567",
            "1001234567",
            "3011234567",
            "11 4444-4444",
            "+3001234567",
            "190",
            "３００１２３４５６７",
        ] {
            assert!(!is_valid_service(v), "{v}");
        }
    }

    #[test]
    fn parse_returns_digits_without_the_ddd_check() {
        assert_eq!(parse("11 4444-4444").unwrap(), "1144444444");
        assert_eq!(parse("(11) 98888-8888").unwrap(), "11988888888");
        assert_eq!(parse(" 11-4444-4444 ").unwrap(), "1144444444");
        assert_eq!(parse("10 3333-3333").unwrap(), "1033333333");
    }

    #[test]
    fn parse_names_the_failing_rule() {
        assert_eq!(
            parse("+55 11 99999-9999"),
            Err(invalid_input(PARSE, "phone.R2"))
        );
        assert_eq!(parse("11 9999999"), Err(invalid_input(PARSE, "phone.R1")));
        assert_eq!(
            parse("11 55555-5555"),
            Err(invalid_input(PARSE, "phone.R4"))
        );
        assert_eq!(parse("1199999999"), Err(invalid_input(PARSE, "phone.R5")));
    }

    #[test]
    fn remove_dialing_code_keeps_other_values() {
        assert_eq!(
            remove_international_dialing_code("+55 11 99999-9999").unwrap(),
            "11 99999-9999"
        );
        assert_eq!(
            remove_international_dialing_code("  +5511999999999  ").unwrap(),
            "11999999999"
        );
        assert_eq!(
            remove_international_dialing_code("55 3333-3333").unwrap(),
            "55 3333-3333"
        );
        assert_eq!(
            remove_international_dialing_code("+1 (2)99999-9999").unwrap(),
            "+1 (2)99999-9999"
        );
    }

    #[test]
    fn remove_dialing_code_names_r9_on_empty_results() {
        let r9 = Err(invalid_input(REMOVE, "phone.R9"));
        let too_long = "1".repeat(257);
        for v in ["", "   ", "+55", "+55   ", too_long.as_str()] {
            assert_eq!(remove_international_dialing_code(v), r9, "{v:?}");
        }
    }

    #[test]
    fn generated_numbers_are_valid_in_both_forms() {
        for _ in 0..200 {
            let canonical = generate();
            assert!(is_valid(&canonical));
            assert_eq!(canonical.len(), 11);
            let formatted = generate_with(GenerateOptions { formatted: true });
            assert!(is_valid(&formatted));
            assert_eq!(formatted.get(3..4), Some("9"));
            assert_eq!(formatted.len(), 13);
        }
    }
}
