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

use crate::check::{mod11_complement, text, weighted};
use crate::error::{bad_check_digit, invalid_input};
use crate::norm::{canonical as normalise, mask};
use crate::{Error, random};

const SEPARATORS: [char; 4] = ['.', '/', '-', ' '];
const LENGTHS: [usize; 1] = [14];
const MASK: &str = "dd.ddd.ddd/dddd-dd";

/// Options for [`generate_with`]. The default is 14 characters.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct GenerateOptions {
    /// Return the masked form `dd.ddd.ddd/dddd-dd`.
    pub formatted: bool,
}

/// Result of [`get_info`] (`cnpj.R12`).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CnpjInfo {
    /// Positions 1-8. May contain letters.
    pub root: String,
    /// Positions 9-12. May contain letters.
    pub branch: String,
    /// Positions 13-14.
    pub check_digits: String,
}

/// Character value used by the weighted sums (`cnpj.R4`).
fn value(c: char) -> u32 {
    u32::from(c).saturating_sub(48)
}

fn canonical(function: &'static str, value: &str) -> Result<String, Error> {
    let s = normalise(function, value, &SEPARATORS, true, &LENGTHS)?;
    if s.chars().skip(12).all(|c| c.is_ascii_digit()) {
        Ok(s)
    } else {
        Err(invalid_input(function))
    }
}

/// DV1 and DV2 over the first twelve values (`cnpj.R5`, `cnpj.R6`).
fn check_digits(v: &[u32]) -> (u32, u32) {
    let dv1 = mod11_complement(weighted(v, &[5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]));
    let mut with_dv1 = v.to_vec();
    with_dv1.push(dv1);
    let dv2 = mod11_complement(weighted(
        &with_dv1,
        &[6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2],
    ));
    (dv1, dv2)
}

fn holds(v: &[u32]) -> bool {
    let (dv1, dv2) = check_digits(v);
    matches!(v, [.., a, b] if *a == dv1 && *b == dv2)
}

fn values(s: &str) -> Vec<u32> {
    s.chars().map(value).collect()
}

/// Whether `value` is a CNPJ with valid check digits (`cnpj.R7`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    canonical("cnpj.isValid", value).is_ok_and(|s| holds(&values(&s)))
}

/// Mask a CNPJ (`cnpj.R9`). Checks the shape only.
///
/// # Errors
///
/// [`Error::InvalidInput`] when the value is not 14 characters after normalisation.
pub fn format(value: &str) -> Result<String, Error> {
    Ok(mask(MASK, &canonical("cnpj.format", value)?))
}

/// The canonical form, 14 characters. Checks the shape only.
///
/// # Errors
///
/// [`Error::InvalidInput`] when the value is not 14 characters after normalisation.
pub fn parse(value: &str) -> Result<String, Error> {
    canonical("cnpj.parse", value)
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
    let (dv1, dv2) = check_digits(&values(&root));
    let s = format!("{root}{}", text(&[dv1, dv2]));
    if options.formatted { mask(MASK, &s) } else { s }
}

/// Root, branch and check digits of a valid CNPJ (`cnpj.R12`).
///
/// # Errors
///
/// [`Error::InvalidInput`] for a bad shape, [`Error::InvalidCheckDigit`] when the
/// check digits do not match.
pub fn get_info(value: &str) -> Result<CnpjInfo, Error> {
    let s = canonical("cnpj.getInfo", value)?;
    if !holds(&values(&s)) {
        return Err(bad_check_digit("cnpj.getInfo"));
    }
    Ok(CnpjInfo {
        root: s.chars().take(8).collect(),
        branch: s.chars().skip(8).take(4).collect(),
        check_digits: s.chars().skip(12).collect(),
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn accepts_numeric_and_alphanumeric_values() {
        for v in [
            "11.222.333/0001-81",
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
            "11222333000182",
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
    fn info_splits_root_branch_and_check_digits() {
        let info = get_info("12.ABC.345/01DE-35").unwrap();
        assert_eq!(info.root, "12ABC345");
        assert_eq!(info.branch, "01DE");
        assert_eq!(info.check_digits, "35");
    }
}
