//! NF-e access key, 44 characters: 43 positions and a check digit (`nfeKey.R1`-`nfeKey.R9`).
//!
//! ```
//! use brasil_interface::nfe_key;
//! let key = "35260711222333000181550010000000011000000013";
//! assert!(nfe_key::is_valid(key));
//! assert_eq!(
//!     nfe_key::format(key).unwrap(),
//!     "3526 0711 2223 3300 0181 5500 1000 0000 0110 0000 0013"
//! );
//! ```

use crate::Error;
use crate::check::{alnum_values, digit_is, mod11_cyclic, note_letters};
use crate::error::{bad_check_digit, invalid_input};
use crate::explain::{Outcome, Recorder, Trace};
use crate::norm::{bounded, mask};

const LENGTH: usize = 44;
const MASK: &str = "dddd dddd dddd dddd dddd dddd dddd dddd dddd dddd dddd";

/// Result of [`get_info`] (`nfeKey.R6`, `nfeKey.R7`).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct NfeKeyInfo {
    /// Positions 1-2: the IBGE code of the UF of the issuer (cUF).
    pub uf: String,
    /// Positions 3-6 (AAMM) as `YYYY-MM`, with the year read as `20AA`.
    pub year_month: String,
    /// Positions 7-20: the issuer CNPJ (alphanumeric from July 2026), or a CPF in some documents.
    pub issuer: String,
    /// Positions 21-22: the model of the document (55 NF-e, 65 NFC-e, and so on).
    pub model: String,
    /// Positions 23-25.
    pub series: String,
    /// Positions 26-34.
    pub number: String,
    /// Position 35: the type of emission.
    pub emission_type: String,
    /// Positions 36-43: the numeric code.
    pub numeric_code: String,
    /// Position 44: the check digit (`nfeKey.R5`).
    pub check_digit: String,
}

/// Trim, drop the spaces, fold ASCII case, then check the characters: a symbol gives `nfeKey.R2`,
/// a letter or digit outside `0-9A-Z` gives `nfeKey.R4`. Then the length (`nfeKey.R1`) and the
/// layout (`nfeKey.R4`). Each error names the rule that failed.
fn canonical(function: &'static str, value: &str) -> Result<String, Error> {
    let trimmed = bounded(value).ok_or_else(|| invalid_input(function, "nfeKey.R1"))?;
    let s: String = trimmed
        .chars()
        .filter(|c| *c != ' ')
        .map(|c| c.to_ascii_uppercase())
        .collect();
    if s.chars().any(|c| !c.is_alphanumeric()) {
        return Err(invalid_input(function, "nfeKey.R2"));
    }
    if !s
        .chars()
        .all(|c| c.is_ascii_digit() || c.is_ascii_uppercase())
    {
        return Err(invalid_input(function, "nfeKey.R4"));
    }
    if s.len() != LENGTH {
        return Err(invalid_input(function, "nfeKey.R1"));
    }
    if layout_ok(&s) {
        Ok(s)
    } else {
        Err(invalid_input(function, "nfeKey.R4"))
    }
}

/// R4: positions 1-6 and 19-44 are digits, positions 7-18 digits or upper-case letters.
fn layout_ok(s: &str) -> bool {
    s.bytes().enumerate().all(|(i, b)| {
        let letters_allowed = (6..18).contains(&i);
        b.is_ascii_digit() || (letters_allowed && b.is_ascii_uppercase())
    })
}

/// Whether the last digit is the mod-11 digit of the characters before it (`nfeKey.R5`).
fn holds(s: &str, t: &mut impl Trace) -> bool {
    let values = alnum_values(s);
    note_letters(t, "nfeKey.R5", s);
    let expected = mod11_cyclic(
        t,
        "nfeKey.R5",
        1..,
        values.get(..LENGTH - 1).unwrap_or(&values),
    );
    digit_is(t, "nfeKey.R5", &values, LENGTH, expected)
}

/// The steps of `isValid`, for `brasili explain`.
pub(crate) fn explain(value: &str, t: &mut Recorder) -> Outcome {
    let s = canonical("nfeKey.explain", value)?;
    let ok = holds(&s, t);
    Ok((s, ok))
}

/// Whether `value` is an NF-e access key: 44 characters after normalisation, the layout of R4 and
/// the check digit of R5 right.
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    canonical("nfeKey.isValid", value).is_ok_and(|s| holds(&s, &mut ()))
}

/// Groups the 44 characters in fours, separated by spaces (`nfeKey.R8`). Checks the shape only.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value breaks R1 to R4.
pub fn format(value: &str) -> Result<String, Error> {
    Ok(mask(MASK, &canonical("nfeKey.format", value)?))
}

/// The 44-character canonical form (`nfeKey.R9`). Checks the shape only.
///
/// # Errors
///
/// As [`format()`].
pub fn parse(value: &str) -> Result<String, Error> {
    canonical("nfeKey.parse", value)
}

/// The fields of a valid NF-e access key (`nfeKey.R6`, `nfeKey.R7`).
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) for a bad shape,
/// [`ErrorKind::InvalidCheckDigit`](crate::ErrorKind::InvalidCheckDigit) when the check digit is wrong.
pub fn get_info(value: &str) -> Result<NfeKeyInfo, Error> {
    let s = canonical("nfeKey.getInfo", value)?;
    if !holds(&s, &mut ()) {
        return Err(bad_check_digit("nfeKey.getInfo", "nfeKey.R5"));
    }
    Ok(NfeKeyInfo {
        uf: s[0..2].to_owned(),
        year_month: format!("20{}-{}", &s[2..4], &s[4..6]),
        issuer: s[6..20].to_owned(),
        model: s[20..22].to_owned(),
        series: s[22..25].to_owned(),
        number: s[25..34].to_owned(),
        emission_type: s[34..35].to_owned(),
        numeric_code: s[35..43].to_owned(),
        check_digit: s[43..44].to_owned(),
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    const KEY: &str = "35260711222333000181550010000000011000000013";

    #[test]
    fn checks_the_check_digit() {
        for v in [
            KEY,
            "35260712ABC34501DE35550010000000011100000008",
            "35260712abc34501de35550010000000011100000008",
            "35260700052998224725550010000000011100000009",
            "3526 0711 2223 3300 0181 5500 1000 0000 0110 0000 0013",
            "35260712ABI34501DE35550010000000011100000007",
        ] {
            assert!(is_valid(v), "{v}");
        }
        for v in [
            "35260711222333000181550010000000011000000014",
            "3526071122233300018155001000000001100000001",
            "A5260711222333000181550010000000011000000013",
            "3526-0711222333000181550010000000011000000013",
            "３5260711222333000181550010000000011000000013",
            "",
        ] {
            assert!(!is_valid(v), "{v}");
        }
        assert!(!is_valid(&"1".repeat(257)));
    }

    #[test]
    fn formats_and_rejects_bad_shape() {
        assert_eq!(
            format(KEY).unwrap(),
            "3526 0711 2223 3300 0181 5500 1000 0000 0110 0000 0013"
        );
        assert_eq!(
            format("35260712abc34501de35550010000000011100000008").unwrap(),
            "3526 0712 ABC3 4501 DE35 5500 1000 0000 0111 0000 0008"
        );
        assert_eq!(
            format("3526071122233300018155001000000001100000001")
                .unwrap_err()
                .rule,
            "nfeKey.R1"
        );
        assert_eq!(format("").unwrap_err().kind.as_str(), "invalid_input");
    }

    #[test]
    fn names_the_rule_a_bad_character_breaks() {
        for (v, rule) in [
            ("3526-0711222333000181550010000000011000000013", "nfeKey.R2"),
            (
                "3526\u{a0}0711 2223 3300 0181 5500 1000 0000 0110 0000 0013",
                "nfeKey.R2",
            ),
            ("A5260711222333000181550010000000011000000013", "nfeKey.R4"),
            ("3526071122233300018155001000000001100000001a", "nfeKey.R4"),
            ("３5260711222333000181550010000000011000000013", "nfeKey.R4"),
            ("3526071122233300018155001000000001100000001", "nfeKey.R1"),
            (
                "35260711222333000181550010000000011000000013 0",
                "nfeKey.R1",
            ),
            ("3526071122233300018155001000000001100000013A", "nfeKey.R4"),
        ] {
            assert_eq!(parse(v).unwrap_err().rule, rule, "{v}");
        }
        assert_eq!(parse(&"1".repeat(257)).unwrap_err().rule, "nfeKey.R1");
    }

    #[test]
    fn parses_to_the_canonical_form() {
        assert_eq!(parse(KEY).unwrap(), KEY);
        assert_eq!(
            parse("35260712abc34501de35550010000000011100000008").unwrap(),
            "35260712ABC34501DE35550010000000011100000008"
        );
        assert_eq!(
            parse("35260711222333000181550010000000011000000014").unwrap(),
            "35260711222333000181550010000000011000000014"
        );
    }

    #[test]
    fn reads_the_fields() {
        let info = get_info(KEY).unwrap();
        assert_eq!(info.uf, "35");
        assert_eq!(info.year_month, "2026-07");
        assert_eq!(info.issuer, "11222333000181");
        assert_eq!(info.model, "55");
        assert_eq!(info.series, "001");
        assert_eq!(info.number, "000000001");
        assert_eq!(info.emission_type, "1");
        assert_eq!(info.numeric_code, "00000001");
        assert_eq!(info.check_digit, "3");

        let alnum = get_info("35260712ABC34501DE35550010000000011100000008").unwrap();
        assert_eq!(alnum.issuer, "12ABC34501DE35");
        assert_eq!(alnum.numeric_code, "10000000");
    }

    #[test]
    fn get_info_names_the_failing_part() {
        let bad_digit = get_info("35260711222333000181550010000000011000000014").unwrap_err();
        assert_eq!(bad_digit.kind.as_str(), "invalid_check_digit");
        assert_eq!(bad_digit.rule, "nfeKey.R5");
        assert_eq!(get_info("").unwrap_err().kind.as_str(), "invalid_input");
    }
}
