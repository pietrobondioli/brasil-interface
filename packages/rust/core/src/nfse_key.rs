//! NFS-e access key, 50 characters: the municipality, the federal identifier, the number, the
//! series, a random code and a check digit (`nfseKey.R1`-`nfseKey.R11`).
//!
//! ```
//! use brasil_interface::nfse_key;
//! let key = "35503082299999999000191000000000012326100000045674";
//! assert!(nfse_key::is_valid(key));
//! assert_eq!(nfse_key::parse(key).unwrap(), key);
//! ```

use crate::Error;
use crate::check::{alnum_values, digit_is, mod11_cyclic, note_letters};
use crate::error::{bad_check_digit, invalid_input};
use crate::explain::{Outcome, Recorder, Trace};
use crate::norm::{all_digits, bounded};

const LENGTH: usize = 50;

/// Result of [`get_info`] (`nfseKey.R9`, `nfseKey.R10`).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct NfseKeyInfo {
    /// Positions 1-7: the IBGE municipality code (cMun).
    pub municipality_code: String,
    /// Position 8: the environment (ambGer).
    pub environment: String,
    /// Position 9: `1` for a CPF issuer, `2` for a CNPJ issuer (`nfseKey.R5`).
    pub federal_id_kind: String,
    /// Positions 10-23: the issuer, a CPF completed with `000` on the left, or a CNPJ (alphanumeric
    /// from July 2026).
    pub federal_id: String,
    /// Positions 24-36: the NFS-e number (nNFSe).
    pub number: String,
    /// Positions 37-40 (AAMM) as `YYYY-MM`, with the year read as `20AA`.
    pub year_month: String,
    /// Positions 41-45: the series of the DPS.
    pub series: String,
    /// Positions 46-49: the random code, letters allowed (`nfseKey.R6`).
    pub random_code: String,
    /// Position 50: the check digit (`nfseKey.R8`).
    pub check_digit: String,
}

/// Trim, drop the spaces, fold ASCII case, then check the characters: a symbol gives `nfseKey.R2`,
/// a letter or digit outside `0-9A-Z` gives `nfseKey.R4`. Then the length (`nfseKey.R1`) and the
/// layout (`nfseKey.R4`). Each error names the rule that failed.
fn canonical(function: &'static str, value: &str) -> Result<String, Error> {
    let trimmed = bounded(value).ok_or_else(|| invalid_input(function, "nfseKey.R1"))?;
    let s: String = trimmed
        .chars()
        .filter(|c| *c != ' ')
        .map(|c| c.to_ascii_uppercase())
        .collect();
    if s.chars().any(|c| !c.is_alphanumeric()) {
        return Err(invalid_input(function, "nfseKey.R2"));
    }
    if !s
        .chars()
        .all(|c| c.is_ascii_digit() || c.is_ascii_uppercase())
    {
        return Err(invalid_input(function, "nfseKey.R4"));
    }
    if s.len() != LENGTH {
        return Err(invalid_input(function, "nfseKey.R1"));
    }
    if layout_ok(&s) {
        Ok(s)
    } else {
        Err(invalid_input(function, "nfseKey.R4"))
    }
}

/// R4: positions 1-9, 22-40 and 50 are digits; positions 10-21 and 41-49 digits or upper-case
/// letters (R5, R6, R7).
fn layout_ok(s: &str) -> bool {
    s.bytes().enumerate().all(|(i, b)| {
        let letters_allowed = (9..21).contains(&i) || (40..49).contains(&i);
        b.is_ascii_digit() || (letters_allowed && b.is_ascii_uppercase())
    })
}

/// R5: position 9 is `1` (CPF) or `2` (CNPJ). A CPF has `000` at 10-12 and digits at 13-23; a
/// CNPJ's characters at 10-23 are already allowed by the layout.
fn federal_id_ok(s: &str) -> bool {
    match &s[8..9] {
        "2" => true,
        "1" => &s[9..12] == "000" && all_digits(&s[12..23]),
        _ => false,
    }
}

/// Shape (R1 to R4) and the federal identifier (R5), or `invalid_input` naming `nfseKey.R5`.
fn shape(function: &'static str, value: &str) -> Result<String, Error> {
    let s = canonical(function, value)?;
    if federal_id_ok(&s) {
        Ok(s)
    } else {
        Err(invalid_input(function, "nfseKey.R5"))
    }
}

/// Whether the last digit is the mod-11 digit of the characters before it (`nfseKey.R8`).
fn holds(s: &str, t: &mut impl Trace) -> bool {
    let values = alnum_values(s);
    note_letters(t, "nfseKey.R8", s);
    let expected = mod11_cyclic(
        t,
        "nfseKey.R8",
        1..,
        values.get(..LENGTH - 1).unwrap_or(&values),
    );
    digit_is(t, "nfseKey.R8", &values, LENGTH, expected)
}

/// The steps of `isValid`, for `brasili explain`.
pub(crate) fn explain(value: &str, t: &mut Recorder) -> Outcome {
    let s = shape("nfseKey.explain", value)?;
    let ok = holds(&s, t);
    Ok((s, ok))
}

/// Whether `value` is an NFS-e access key: 50 characters after normalisation, the layout and the
/// federal identifier rules, and the check digit (R8) right.
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    shape("nfseKey.isValid", value).is_ok_and(|s| holds(&s, &mut ()))
}

/// The 50-character canonical form (`nfseKey.R11`). Checks the shape and the federal identifier
/// only, not the check digit.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value breaks R1 to R7.
pub fn parse(value: &str) -> Result<String, Error> {
    shape("nfseKey.parse", value)
}

/// The fields of a valid NFS-e access key (`nfseKey.R9`, `nfseKey.R10`).
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) for a bad shape,
/// [`ErrorKind::InvalidCheckDigit`](crate::ErrorKind::InvalidCheckDigit) when the check digit is wrong.
pub fn get_info(value: &str) -> Result<NfseKeyInfo, Error> {
    let s = shape("nfseKey.getInfo", value)?;
    if !holds(&s, &mut ()) {
        return Err(bad_check_digit("nfseKey.getInfo", "nfseKey.R8"));
    }
    Ok(NfseKeyInfo {
        municipality_code: s[0..7].to_owned(),
        environment: s[7..8].to_owned(),
        federal_id_kind: s[8..9].to_owned(),
        federal_id: s[9..23].to_owned(),
        number: s[23..36].to_owned(),
        year_month: format!("20{}-{}", &s[36..38], &s[38..40]),
        series: s[40..45].to_owned(),
        random_code: s[45..49].to_owned(),
        check_digit: s[49..50].to_owned(),
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    const KEY: &str = "35503082299999999000191000000000012326100000045674";

    #[test]
    fn checks_the_check_digit() {
        for v in [
            KEY,
            "35503082212ABC34501DE350000000000001260700001A1B23",
            "35503082212ABC34501DE350000000000001260700001a1b23",
            "355030821000529982247250000000000001260700001A1B22",
            "3550308 2299999999000 191000000000012326100000045674",
            "3550308229999999900019100000000001232610A000145678",
        ] {
            assert!(is_valid(v), "{v}");
        }
        for v in [
            "31062001251235800000112230000000173023019580208160",
            "35503082399999999000191000000000012326100000045674",
            "NFS35503082299999999000191000000000012326100000045674",
            "3550308229999999900019100000000001232610000004567",
            "A5503082299999999000191000000000012326100000045674",
            "355030821123529982247250000000000001260700001A1B20",
            "",
        ] {
            assert!(!is_valid(v), "{v}");
        }
        assert!(!is_valid(&"1".repeat(257)));
    }

    #[test]
    fn names_the_rule_a_bad_value_breaks() {
        for (v, rule) in [
            (
                "3550308229999999900019100000000001232610000004567",
                "nfseKey.R1",
            ),
            (
                "3550308229999999900019100000000001232610000004567\u{a0}4",
                "nfseKey.R2",
            ),
            (
                "35503082299999999000191000000000012326100000045674 0",
                "nfseKey.R1",
            ),
            (
                "A5503082299999999000191000000000012326100000045674",
                "nfseKey.R4",
            ),
            (
                "355030822999999990001910000000000123261000000456740",
                "nfseKey.R1",
            ),
            (
                "3550308229999999900019100000000001232610000004567-",
                "nfseKey.R2",
            ),
            (
                "35503082399999999000191000000000012326100000045674",
                "nfseKey.R5",
            ),
            (
                "355030821123529982247250000000000001260700001A1B22",
                "nfseKey.R5",
            ),
            (
                "3550308229999999900019100000000001232610000004567b",
                "nfseKey.R4",
            ),
            (
                "３5503082299999999000191000000000012326100000045674",
                "nfseKey.R4",
            ),
        ] {
            assert_eq!(parse(v).unwrap_err().rule, rule, "{v}");
        }
        assert_eq!(parse(&"1".repeat(257)).unwrap_err().rule, "nfseKey.R1");
    }

    #[test]
    fn rejects_a_cpf_with_letters_in_its_digits() {
        // Position 9 is `1`, 10-12 are `000`, and position 13 is a letter.
        let cpf_letter = "355030821000A29982247250000000000001260700001A1B22";
        assert_eq!(parse(cpf_letter).unwrap_err().rule, "nfseKey.R5");
    }

    #[test]
    fn parses_to_the_canonical_form() {
        assert_eq!(parse(KEY).unwrap(), KEY);
        assert_eq!(
            parse("3550308 2299999999000 191000000000012326100000045674").unwrap(),
            KEY
        );
        assert_eq!(
            parse("31062001251235800000112230000000173023019580208160").unwrap(),
            "31062001251235800000112230000000173023019580208160"
        );
        assert_eq!(
            parse("35503082212ABC34501DE350000000000001260700001a1b23").unwrap(),
            "35503082212ABC34501DE350000000000001260700001A1B23"
        );
    }

    #[test]
    fn reads_the_fields() {
        let info = get_info(KEY).unwrap();
        assert_eq!(info.municipality_code, "3550308");
        assert_eq!(info.environment, "2");
        assert_eq!(info.federal_id_kind, "2");
        assert_eq!(info.federal_id, "99999999000191");
        assert_eq!(info.number, "0000000000123");
        assert_eq!(info.year_month, "2026-10");
        assert_eq!(info.series, "00000");
        assert_eq!(info.random_code, "4567");
        assert_eq!(info.check_digit, "4");

        let cnpj = get_info("35503082212ABC34501DE350000000000001260700001A1B23").unwrap();
        assert_eq!(cnpj.federal_id, "12ABC34501DE35");
        assert_eq!(cnpj.year_month, "2026-07");
        assert_eq!(cnpj.random_code, "A1B2");
    }

    #[test]
    fn get_info_names_the_failing_part() {
        let bad_digit = get_info("31062001251235800000112230000000173023019580208160").unwrap_err();
        assert_eq!(bad_digit.kind.as_str(), "invalid_check_digit");
        assert_eq!(bad_digit.rule, "nfseKey.R8");
        let bad_shape = get_info("35503082399999999000191000000000012326100000045674").unwrap_err();
        assert_eq!(bad_shape.kind.as_str(), "invalid_input");
        assert_eq!(bad_shape.rule, "nfseKey.R5");
        assert_eq!(get_info("").unwrap_err().kind.as_str(), "invalid_input");
    }
}
