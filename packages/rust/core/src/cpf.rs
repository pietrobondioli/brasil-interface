//! CPF: 11 digits, the last two are check digits (`cpf.R1`-`cpf.R11`).
//!
//! ```
//! use brasil_interface::cpf;
//! assert!(cpf::is_valid("172.868.097-25"));
//! assert_eq!(cpf::format("17286809725").unwrap(), "172.868.097-25");
//! ```

use crate::check::{NOT_ALL_SAME, all_same, digit_is, digits, mod11_complement, text, weighted};
use crate::error::{bad_check_digit, invalid_input};
use crate::explain::{Outcome, Recorder, Trace};
use crate::generated_data::CPF_REGIONS;
use crate::norm::{Shape, Steps, canonical as normalise, mask};
use crate::{Error, random};

const SHAPE: Shape = Shape {
    separators: &['.', '-', ' '],
    alnum: false,
    lengths: &[11],
    rule: "cpf.R1",
    steps: Some(Steps {
        symbol: "cpf.R2",
        alphabet: "cpf.R1",
        length: "cpf.R1",
    }),
};
const MASK: &str = "ddd.ddd.ddd-dd";

/// Options for [`format_with`]. The default is the plain mask.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct FormatOptions {
    /// Hide the fiscal region and the check digits: `***.ddd.ddd-**` (`cpf.R8`).
    pub obfuscate: bool,
}

/// Options for [`generate_with`]. The default is 11 digits.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct GenerateOptions {
    /// Return the masked form `ddd.ddd.ddd-dd`.
    pub formatted: bool,
}

/// Result of [`get_info`] (`cpf.R6`).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CpfInfo {
    /// The 9th digit, as text.
    pub fiscal_region: String,
    /// UFs that the fiscal region covers.
    pub states: Vec<&'static str>,
}

fn canonical(function: &'static str, value: &str) -> Result<String, Error> {
    normalise(function, value, &SHAPE)
}

/// DV1, position 10 (`cpf.R3`). Reads the first nine digits of `d`.
fn dv1(d: &[u32], t: &mut impl Trace) -> u32 {
    let sum = weighted(t, "cpf.R3", 1.., d, &[10, 9, 8, 7, 6, 5, 4, 3, 2]);
    mod11_complement(t, "cpf.R3", sum)
}

/// The rule the wrong check digit breaks: `cpf.R4` when DV1 is right, else `cpf.R3`.
fn wrong_digit_rule(d: &[u32]) -> &'static str {
    if d.get(9).copied() == Some(dv1(d, &mut ())) {
        "cpf.R4"
    } else {
        "cpf.R3"
    }
}

/// DV2, position 11 (`cpf.R4`). Reads the first ten digits of `d`.
fn dv2(d: &[u32], t: &mut impl Trace) -> u32 {
    let sum = weighted(t, "cpf.R4", 1.., d, &[11, 10, 9, 8, 7, 6, 5, 4, 3, 2]);
    mod11_complement(t, "cpf.R4", sum)
}

/// The check digits match and the digits are not all the same (`cpf.R3`-`cpf.R5`).
pub(crate) fn holds(d: &[u32], t: &mut impl Trace) -> bool {
    let first = dv1(d, t);
    let first_ok = digit_is(t, "cpf.R3", d, 10, first);
    let second = dv2(d, t);
    let second_ok = digit_is(t, "cpf.R4", d, 11, second);
    t.rule("cpf.R5", NOT_ALL_SAME, !all_same(d)) && first_ok && second_ok
}

/// The steps of `isValid`, for `brasili explain`.
pub(crate) fn explain(value: &str, t: &mut Recorder) -> Outcome {
    let s = canonical("cpf.explain", value)?;
    let ok = holds(&digits(&s), t);
    Ok((s, ok))
}

/// Whether `value` is a CPF with valid check digits (`cpf.R1`-`cpf.R5`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    canonical("cpf.isValid", value).is_ok_and(|s| holds(&digits(&s), &mut ()))
}

/// Mask a CPF (`cpf.R7`). Checks the shape only.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is not 11 digits after normalisation.
pub fn format(value: &str) -> Result<String, Error> {
    format_with(value, FormatOptions::default())
}

/// [`format()`] with options.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is not 11 digits after normalisation.
pub fn format_with(value: &str, options: FormatOptions) -> Result<String, Error> {
    let s = canonical("cpf.format", value)?;
    Ok(if options.obfuscate {
        mask(
            "***.ddd.ddd-**",
            &s.chars().skip(3).take(6).collect::<String>(),
        )
    } else {
        mask(MASK, &s)
    })
}

/// The canonical form, 11 digits. Checks the shape only.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is not 11 digits after normalisation.
pub fn parse(value: &str) -> Result<String, Error> {
    canonical("cpf.parse", value)
}

/// A random valid CPF in canonical form. Test data only (`cpf.R10`).
#[must_use]
pub fn generate() -> String {
    generate_with(GenerateOptions::default())
}

/// [`generate`] with options. Test data only (`cpf.R10`).
#[must_use]
pub fn generate_with(options: GenerateOptions) -> String {
    let mut d = random::digits_not_all_same(9);
    d.push(dv1(&d, &mut ()));
    d.push(dv2(&d, &mut ()));
    if options.formatted {
        mask(MASK, &text(&d))
    } else {
        text(&d)
    }
}

/// Region and states of a valid CPF (`cpf.R6`).
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) for a bad shape or an all-same value (C-SIG-6),
/// [`ErrorKind::InvalidCheckDigit`](crate::ErrorKind::InvalidCheckDigit) when the check digits fail.
pub fn get_info(value: &str) -> Result<CpfInfo, Error> {
    let d = digits(&canonical("cpf.getInfo", value)?);
    if all_same(&d) {
        return Err(invalid_input("cpf.getInfo", "cpf.R5"));
    }
    if !holds(&d, &mut ()) {
        return Err(bad_check_digit("cpf.getInfo", wrong_digit_rule(&d)));
    }
    let fiscal_region = d.get(8).map(u32::to_string).unwrap_or_default();
    let states = CPF_REGIONS
        .iter()
        .find(|(r, _)| *r == fiscal_region)
        .map_or(&[][..], |(_, s)| *s);
    Ok(CpfInfo {
        fiscal_region,
        states: states.to_vec(),
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn accepts_known_values_with_any_separators() {
        for v in [
            "172.868.097-25",
            "17286809725",
            " 172 868 097 25 ",
            "123.456.789-09",
        ] {
            assert!(is_valid(v), "{v}");
        }
    }

    #[test]
    fn rejects_bad_check_digits_all_same_and_bad_shape() {
        for v in [
            "17286809726",
            "11111111111",
            "00000000000",
            "1728680972",
            "172/868/097-25",
            "",
        ] {
            assert!(!is_valid(v), "{v}");
        }
    }

    #[test]
    fn formats_and_obfuscates() {
        assert_eq!(format("17286809725").unwrap(), "172.868.097-25");
        let hidden = FormatOptions { obfuscate: true };
        assert_eq!(
            format_with("17286809725", hidden).unwrap(),
            "***.868.097-**"
        );
        assert!(format("1728680972").is_err());
    }

    #[test]
    fn parse_is_canonical() {
        assert_eq!(parse(" 172.868.097-25 ").unwrap(), "17286809725");
    }

    #[test]
    fn generated_values_are_valid() {
        for _ in 0..200 {
            assert!(is_valid(&generate()));
            let masked = generate_with(GenerateOptions { formatted: true });
            assert!(is_valid(&masked));
            assert_eq!(masked.len(), 14);
        }
    }

    #[test]
    fn wrong_first_digit_alone_fails_the_first_check_digit() {
        assert!(!is_valid("515.455.609-88"));
        assert_eq!(
            get_info("51545560988"),
            Err(bad_check_digit("cpf.getInfo", "cpf.R3"))
        );
    }

    #[test]
    fn info_reports_region_and_states() {
        let info = get_info("172.868.097-25").unwrap();
        assert_eq!(info.fiscal_region, "7");
        assert_eq!(info.states, Vec::<&str>::new());
        assert_eq!(get_info("123.456.789-09").unwrap().states, ["PR", "SC"]);
        assert_eq!(
            get_info("11111111111"),
            Err(invalid_input("cpf.getInfo", "cpf.R5"))
        );
        assert_eq!(
            get_info("17286809726"),
            Err(bad_check_digit("cpf.getInfo", "cpf.R4"))
        );
        assert_eq!(
            get_info("91642478735"),
            Err(bad_check_digit("cpf.getInfo", "cpf.R3"))
        );
        assert_eq!(
            get_info("1728680972"),
            Err(invalid_input("cpf.getInfo", "cpf.R1"))
        );
    }
}
