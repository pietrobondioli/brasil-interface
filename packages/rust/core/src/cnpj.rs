//! CNPJ: 14 characters, alphanumeric since 07/2026 (`cnpj.R1`-`cnpj.R13`).
//!
//! Positions 1-12 are `0-9` or `A-Z`. Positions 13-14 are digits. A letter has
//! the value of its ASCII code minus 48, so `A` is 17 and `Z` is 42.
//!
//! ```
//! use brasil_interface::cnpj;
//! assert!(cnpj::is_valid("12.ABC.345/01DE-35"));
//! assert_eq!(cnpj::format("12abc34501de35").unwrap(), "12.ABC.345/01DE-35");
//! ```

use crate::check::{alnum_values, digit_is, mod11_complement, note_letters, text, weighted};
use crate::error::{bad_check_digit, invalid_input};
use crate::explain::{Outcome, Recorder, Trace};
use crate::norm::{Shape, Steps, canonical as normalise, mask};
use crate::{Error, random};

const SHAPE: Shape = Shape {
    separators: &['.', '/', '-', ' '],
    alnum: true,
    lengths: &[14],
    rule: "cnpj.R1",
    steps: Some(Steps {
        symbol: "cnpj.R2",
        alphabet: "cnpj.R1",
        length: "cnpj.R1",
    }),
};
const MASK: &str = "dd.ddd.ddd/dddd-dd";

/// Options for [`generate_with`]. The default is 14 characters.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct GenerateOptions {
    /// Return the masked form `dd.ddd.ddd/dddd-dd`.
    pub formatted: bool,
}

/// Result of [`get_info`] (`cnpj.R12`). Root and branch may hold letters.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CnpjInfo {
    /// Positions 1-8.
    pub root: String,
    /// Positions 9-12.
    pub branch: String,
    /// Positions 13-14: the two check digits.
    pub check_digits: String,
}

fn canonical(function: &'static str, value: &str) -> Result<String, Error> {
    let s = normalise(function, value, &SHAPE)?;
    if s.chars().skip(12).all(|c| c.is_ascii_digit()) {
        Ok(s)
    } else {
        Err(invalid_input(function, "cnpj.R1"))
    }
}

/// DV1 over the first twelve values (`cnpj.R5`).
fn dv1(v: &[u32], t: &mut impl Trace) -> u32 {
    let sum = weighted(t, "cnpj.R5", 1.., v, &[5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]);
    mod11_complement(t, "cnpj.R5", sum)
}

/// DV2 over the first twelve values and DV1 (`cnpj.R6`).
fn dv2(v: &[u32], t: &mut impl Trace) -> u32 {
    let weights = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];
    let sum = weighted(t, "cnpj.R6", 1.., v, &weights);
    mod11_complement(t, "cnpj.R6", sum)
}

/// The rule of the first wrong check digit: `cnpj.R5` for DV1, `cnpj.R6` for DV2, `None` when both hold.
/// `s` is a canonical 14-character CNPJ.
pub(crate) fn wrong_digit_rule(s: &str, t: &mut impl Trace) -> Option<&'static str> {
    let v = alnum_values(s);
    note_letters(t, "cnpj.R4", s);
    let first = dv1(&v, t);
    let first_ok = digit_is(t, "cnpj.R5", &v, 13, first);
    note_letters(t, "cnpj.R4", s);
    let second = dv2(&v, t);
    let second_ok = digit_is(t, "cnpj.R6", &v, 14, second);
    if !first_ok {
        Some("cnpj.R5")
    } else if !second_ok {
        Some("cnpj.R6")
    } else {
        None
    }
}

/// The steps of `isValid`, for `brasili explain`.
pub(crate) fn explain(value: &str, t: &mut Recorder) -> Outcome {
    let s = canonical("cnpj.explain", value)?;
    let ok = wrong_digit_rule(&s, t).is_none();
    Ok((s, ok))
}

/// Whether `value` is a CNPJ with valid check digits (`cnpj.R7`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    canonical("cnpj.isValid", value).is_ok_and(|s| wrong_digit_rule(&s, &mut ()).is_none())
}

/// Mask a CNPJ (`cnpj.R9`). Checks the shape only.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is not 14 characters after normalisation.
pub fn format(value: &str) -> Result<String, Error> {
    Ok(mask(MASK, &canonical("cnpj.format", value)?))
}

/// The canonical form, 14 characters. Checks the shape only.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is not 14 characters after normalisation.
pub fn parse(value: &str) -> Result<String, Error> {
    canonical("cnpj.parse", value)
}

/// Root, branch and check digits of a valid CNPJ (`cnpj.R12`).
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) (`cnpj.R1`) for a bad shape, checked first;
/// [`ErrorKind::InvalidCheckDigit`](crate::ErrorKind::InvalidCheckDigit) with `cnpj.R5` or `cnpj.R6` when a check
/// digit is wrong.
pub fn get_info(value: &str) -> Result<CnpjInfo, Error> {
    let s = canonical("cnpj.getInfo", value)?;
    if let Some(rule) = wrong_digit_rule(&s, &mut ()) {
        return Err(bad_check_digit("cnpj.getInfo", rule));
    }
    Ok(CnpjInfo {
        root: s[..8].to_owned(),
        branch: s[8..12].to_owned(),
        check_digits: s[12..].to_owned(),
    })
}

/// A random valid CNPJ in canonical form. Test data only (`cnpj.R11`).
#[must_use]
pub fn generate() -> String {
    generate_with(GenerateOptions::default())
}

/// [`generate`] with options. Test data only (`cnpj.R11`).
#[must_use]
pub fn generate_with(options: GenerateOptions) -> String {
    // Positions 1-12 are uniform over 0-9 and A-Z (`cnpj.R1`).
    let root: String = (0..12)
        .map(|_| char::from_digit(random::below(36), 36).map_or('0', |c| c.to_ascii_uppercase()))
        .collect();
    let mut v = alnum_values(&root);
    let first = dv1(&v, &mut ());
    v.push(first);
    let s = format!("{root}{}", text(&[first, dv2(&v, &mut ())]));
    if options.formatted { mask(MASK, &s) } else { s }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn accepts_numeric_and_alphanumeric_values() {
        for v in [
            "82.694.276/0001-81",
            "12.ABC.345/01DE-35",
            "12abc34501de35",
            "AA.345.678/0003-86",
        ] {
            assert!(is_valid(v), "{v}");
        }
    }

    #[test]
    fn rejects_bad_check_digits_and_bad_shape() {
        for v in [
            "82694276000182",
            "12.ABC.345/01DE-36",
            "12.ABC.345/01DE-3A",
            "1222333000181",
            "12.ABC.345/01DE-35!",
        ] {
            assert!(!is_valid(v), "{v}");
        }
    }

    #[test]
    fn formats_and_parses() {
        assert_eq!(format("12abc34501de35").unwrap(), "12.ABC.345/01DE-35");
        assert_eq!(parse("12.ABC.345/01DE-35").unwrap(), "12ABC34501DE35");
    }

    #[test]
    fn generated_values_are_valid() {
        for _ in 0..200 {
            assert!(is_valid(&generate()));
            let masked = generate_with(GenerateOptions { formatted: true });
            assert!(is_valid(&masked));
            assert_eq!(masked.len(), 18);
        }
    }

    #[test]
    fn get_info_splits_root_branch_and_check_digits() {
        assert_eq!(
            get_info("12.ABC.345/01DE-35"),
            Ok(CnpjInfo {
                root: "12ABC345".into(),
                branch: "01DE".into(),
                check_digits: "35".into(),
            })
        );
        assert_eq!(get_info("82694276000181").unwrap().branch, "0001");
    }

    #[test]
    fn wrong_first_digit_alone_fails_the_first_check_digit() {
        assert!(!is_valid("41.526.776/0001-37"));
        assert_eq!(
            get_info("41526776000137"),
            Err(bad_check_digit("cnpj.getInfo", "cnpj.R5"))
        );
    }

    #[test]
    fn get_info_names_the_wrong_check_digit() {
        assert_eq!(
            get_info("12ABC34501DE25"),
            Err(bad_check_digit("cnpj.getInfo", "cnpj.R5"))
        );
        assert_eq!(
            get_info("12ABC34501DE36"),
            Err(bad_check_digit("cnpj.getInfo", "cnpj.R6"))
        );
    }

    #[test]
    fn get_info_checks_the_shape_first() {
        for v in ["12ABC34501DE3", "", "12ABC34501DE35X", "12ABC34501DE3A"] {
            assert_eq!(
                get_info(v),
                Err(invalid_input("cnpj.getInfo", "cnpj.R1")),
                "{v}"
            );
        }
    }
}
