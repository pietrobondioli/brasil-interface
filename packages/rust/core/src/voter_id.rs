//! Voter ID (título de eleitor): 12 digits (`voterId.R1`-`voterId.R14`).
//!
//! Positions 1-8 are the sequence, 9-10 the UF code (`01` SP ... `28` Exterior),
//! 11-12 the check digits. SP (`01`) and MG (`02`) accept a check digit 0 when the
//! remainder is 0, but only in [`Mode::Permissive`] (`voterId.R7`).
//!
//! ```
//! use brasil_interface::voter_id::{self, IsValidOptions, Mode};
//! assert!(voter_id::is_valid("102345670388"));
//! assert!(voter_id::is_valid_with("100000010108", IsValidOptions { mode: Mode::Permissive }));
//! assert!(!voter_id::is_valid_with("100000010108", IsValidOptions { mode: Mode::Strict }));
//! ```

use crate::check::{digits, text, weighted};
use crate::error::{bad_check_digit, invalid_input};
use crate::norm::canonical as normalise;
use crate::{Error, random};

const SEPARATORS: [char; 1] = [' '];
const LENGTHS: [usize; 1] = [12];
/// UF code to UF name (`voterId.R3`).
const UFS: [(u32, &str); 28] = [
    (1, "SP"),
    (2, "MG"),
    (3, "RJ"),
    (4, "RS"),
    (5, "BA"),
    (6, "PR"),
    (7, "CE"),
    (8, "PE"),
    (9, "SC"),
    (10, "GO"),
    (11, "MA"),
    (12, "PB"),
    (13, "PA"),
    (14, "ES"),
    (15, "PI"),
    (16, "RN"),
    (17, "AL"),
    (18, "MT"),
    (19, "MS"),
    (20, "DF"),
    (21, "SE"),
    (22, "AM"),
    (23, "RO"),
    (24, "AC"),
    (25, "AP"),
    (26, "RR"),
    (27, "TO"),
    (28, "Exterior"),
];

/// How strictly the check digits are read (`voterId.R7`, C-MODE-1).
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub enum Mode {
    /// SP and MG with remainder 0 accept check digit 0 or 1.
    #[default]
    Permissive,
    /// Remainder 0 gives 1 for SP and MG, 0 elsewhere.
    Strict,
}

/// Options for [`is_valid_with`]. The default is [`Mode::Permissive`].
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct IsValidOptions {
    /// The check-digit mode.
    pub mode: Mode,
}

/// Result of [`get_info`] (`voterId.R10`).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct VoterIdInfo {
    /// UF of issue, e.g. `RJ`, or `Exterior` for code 28.
    pub uf: &'static str,
}

fn canonical(function: &'static str, value: &str) -> Result<String, Error> {
    normalise(function, value, &SEPARATORS, false, &LENGTHS)
}

fn uf_name(code: u32) -> Option<&'static str> {
    UFS.iter().find(|(c, _)| *c == code).map(|(_, name)| *name)
}

/// The digit a remainder gives in strict mode (`voterId.R7`).
fn strict_digit(remainder: u32, sp_or_mg: bool) -> u32 {
    match remainder {
        10 => 0,
        0 if sp_or_mg => 1,
        r => r,
    }
}

/// Whether a written check digit is accepted for a remainder in the given mode.
fn digit_ok(written: u32, remainder: u32, sp_or_mg: bool, mode: Mode) -> bool {
    written == strict_digit(remainder, sp_or_mg)
        || (mode == Mode::Permissive && remainder == 0 && sp_or_mg && written == 0)
}

/// UF code from positions 9-10, when the value has 12 digits.
fn uf_code(d: &[u32]) -> Option<u32> {
    match d {
        [.., hi, lo, _, _] => Some(hi * 10 + lo),
        _ => None,
    }
}

fn holds(d: &[u32], mode: Mode) -> bool {
    let (Some(uf), [.., dv1, dv2]) = (uf_code(d), d) else {
        return false;
    };
    if !(1..=28).contains(&uf) {
        return false;
    }
    let sp_or_mg = uf == 1 || uf == 2;
    let r1 = weighted(d, &[2, 3, 4, 5, 6, 7, 8, 9]) % 11;
    // DV2 reads DV1 as written (`voterId.R6`), in both modes.
    let r2 = weighted(d.get(8..).unwrap_or(&[]), &[7, 8, 9]) % 11;
    digit_ok(*dv1, r1, sp_or_mg, mode) && digit_ok(*dv2, r2, sp_or_mg, mode)
}

/// Whether `value` is a voter ID with valid check digits (`voterId.R1`-`voterId.R9`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    is_valid_with(value, IsValidOptions::default())
}

/// [`is_valid`] with options.
#[must_use]
pub fn is_valid_with(value: &str, options: IsValidOptions) -> bool {
    canonical("voterId.isValid", value).is_ok_and(|s| holds(&digits(&s), options.mode))
}

/// Always [`Error::Unsupported`]: no display mask is sourced (`voterId.R13`).
///
/// # Errors
///
/// Always [`Error::Unsupported`].
pub fn format(_value: &str) -> Result<String, Error> {
    Err(Error::Unsupported {
        function: "voterId.format",
        message: "no display mask is defined",
    })
}

/// The canonical form, 12 digits. Checks the shape only (`voterId.R12`).
///
/// # Errors
///
/// [`Error::InvalidInput`] when the value is not 12 digits after normalisation.
pub fn parse(value: &str) -> Result<String, Error> {
    canonical("voterId.parse", value)
}

/// A random valid voter ID (strict mode), UF 01-28. Test data only (`voterId.R14`).
#[must_use]
pub fn generate() -> String {
    let mut d = random::digits(8);
    let uf = 1 + random::below(28);
    let (hi, lo) = (uf / 10, uf % 10);
    d.extend([hi, lo]);
    let sp_or_mg = uf == 1 || uf == 2;
    let dv1 = strict_digit(weighted(&d, &[2, 3, 4, 5, 6, 7, 8, 9]) % 11, sp_or_mg);
    let dv2 = strict_digit(weighted(&[hi, lo, dv1], &[7, 8, 9]) % 11, sp_or_mg);
    d.extend([dv1, dv2]);
    text(&d)
}

/// UF of issue of a valid voter ID (`voterId.R10`).
///
/// # Errors
///
/// [`Error::InvalidInput`] for a bad shape or a UF code outside 01-28,
/// [`Error::InvalidCheckDigit`] when the check digits do not match.
pub fn get_info(value: &str) -> Result<VoterIdInfo, Error> {
    let d = digits(&canonical("voterId.getInfo", value)?);
    let uf = uf_code(&d)
        .and_then(uf_name)
        .ok_or_else(|| invalid_input("voterId.getInfo"))?;
    if !holds(&d, Mode::Permissive) {
        return Err(bad_check_digit("voterId.getInfo"));
    }
    Ok(VoterIdInfo { uf })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn accepts_contract_examples_in_both_modes() {
        for v in [
            "102345670388",
            "004356870906",
            "100000010116",
            "100000080281",
        ] {
            assert!(
                is_valid_with(v, IsValidOptions { mode: Mode::Strict }),
                "{v}"
            );
        }
    }

    #[test]
    fn sp_and_mg_zero_remainder_differs_by_mode() {
        let strict = IsValidOptions { mode: Mode::Strict };
        assert!(is_valid("100000010108"));
        assert!(!is_valid_with("100000010108", strict));
        assert!(is_valid("100000080280"));
        assert!(!is_valid_with("100000080280", strict));
    }

    #[test]
    fn rejects_bad_uf_check_digits_and_shape() {
        for v in [
            "102345672984",
            "102345670389",
            "10234567038",
            "1023456703888",
        ] {
            assert!(!is_valid(v), "{v}");
        }
    }

    #[test]
    fn info_gives_uf_and_rejects_bad_uf() {
        assert_eq!(get_info("102345670388").unwrap().uf, "RJ");
        assert_eq!(get_info("102345672887").unwrap().uf, "Exterior");
        assert_eq!(
            get_info("102345672984").unwrap_err().kind(),
            "invalid_input"
        );
        assert_eq!(
            get_info("102345670389").unwrap_err().kind(),
            "invalid_check_digit"
        );
    }

    #[test]
    fn generated_values_are_valid_in_strict_mode() {
        let strict = IsValidOptions { mode: Mode::Strict };
        for _ in 0..200 {
            assert!(is_valid_with(&generate(), strict));
        }
    }

    #[test]
    fn format_is_unsupported() {
        assert_eq!(format("102345670388").unwrap_err().kind(), "unsupported");
        assert_eq!(parse("1023 4567 0388").unwrap(), "102345670388");
    }
}
