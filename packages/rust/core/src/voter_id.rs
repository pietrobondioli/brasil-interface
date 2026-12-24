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

use crate::check::{digits, remainder, ten_is_zero, text, weighted};
use crate::error::{bad_check_digit, invalid_input};
use crate::explain::{Outcome, Recorder, Trace};
use crate::generated_data::VOTER_ID_UF_CODES;
use crate::norm::canonical as normalise;
use crate::norm::{Shape, Steps};
use crate::{Error, random};

const SHAPE: Shape = Shape {
    separators: &[' '],
    alnum: false,
    lengths: &[12],
    rule: "voterId.R1",
    steps: Some(Steps {
        symbol: "voterId.R2",
        alphabet: "voterId.R2",
        length: "voterId.R1",
    }),
};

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
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct VoterIdInfo {
    /// The UF of issue: a two-letter code, or `Exterior` for code 28.
    pub uf: &'static str,
}

fn canonical(function: &'static str, value: &str) -> Result<String, Error> {
    normalise(function, value, &SHAPE)
}

/// The digit a strict value has for `remainder` (`voterId.R7`): 10 gives 0, and 0 gives 1 in SP and MG.
fn strict_digit(t: &mut impl Trace, remainder: u32, sp_or_mg: bool) -> u32 {
    if remainder == 0 && sp_or_mg {
        t.note("voterId.R7", || {
            "in SP and MG (01, 02) 0 gives 1".to_owned()
        });
        1
    } else {
        ten_is_zero(t, "voterId.R7", remainder)
    }
}

/// Whether the digit at `position` is the one `sum` gives. In permissive mode SP and MG may also
/// write the 0 of a remainder of 0 (`voterId.R7`).
fn digit_ok(
    t: &mut impl Trace,
    rule: &'static str,
    d: &[u32],
    position: usize,
    sum: u32,
    mode: Mode,
) -> bool {
    let r = remainder(t, rule, sum, 11);
    let expected = strict_digit(t, r, is_sp_or_mg(d));
    let zero_too = mode == Mode::Permissive && r == 0 && expected == 1;
    if zero_too {
        t.note("voterId.R7", || "permissive mode also takes 0".to_owned());
    }
    let written = d.get(position - 1);
    let ok = written == Some(&expected) || (zero_too && written == Some(&0));
    let accepted = [Some(expected), zero_too.then_some(0)];
    t.digit(rule, [position], accepted.into_iter().flatten(), ok)
}

/// The UF code, positions 9-10.
fn uf_code(d: &[u32]) -> u32 {
    d.iter().skip(8).take(2).fold(0, |n, x| n * 10 + x)
}

/// UF 01 and 02 have their own remainder map (`voterId.R7`).
fn is_sp_or_mg(d: &[u32]) -> bool {
    matches!(uf_code(d), 1 | 2)
}

/// The sum for DV1 (`voterId.R5`).
fn sum1(t: &mut impl Trace, d: &[u32]) -> u32 {
    weighted(t, "voterId.R5", 1.., d, &[2, 3, 4, 5, 6, 7, 8, 9])
}

/// The sum for DV2, which reads DV1 as written (`voterId.R6`), in both modes.
fn sum2(t: &mut impl Trace, d: &[u32]) -> u32 {
    weighted(t, "voterId.R6", 9.., d.get(8..).unwrap_or(&[]), &[7, 8, 9])
}

/// The rule of the first wrong check digit in `mode`: DV1 (`voterId.R5`), then DV2 (`voterId.R6`).
fn wrong_digit_rule(d: &[u32], mode: Mode, t: &mut impl Trace) -> Option<&'static str> {
    let s1 = sum1(t, d);
    let first = digit_ok(t, "voterId.R5", d, 11, s1, mode);
    let s2 = sum2(t, d);
    let second = digit_ok(t, "voterId.R6", d, 12, s2, mode);
    if first {
        (!second).then_some("voterId.R6")
    } else {
        Some("voterId.R5")
    }
}

/// Both check digits, and the UF code (`voterId.R4`-`voterId.R7`), of the 12 digits `d`.
fn holds(d: &[u32], mode: Mode, t: &mut impl Trace) -> bool {
    let uf = (1..=28).contains(&uf_code(d));
    let uf_ok = t.rule("voterId.R4", "the UF code (positions 9-10) is 01 to 28", uf);
    wrong_digit_rule(d, mode, t).is_none() && uf_ok
}

/// The steps of `isValid`, for `brasili explain`.
pub(crate) fn explain(value: &str, t: &mut Recorder) -> Outcome {
    let s = canonical("voterId.explain", value)?;
    let ok = holds(&digits(&s), Mode::Permissive, t);
    Ok((s, ok))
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
    canonical("voterId.isValid", value).is_ok_and(|s| holds(&digits(&s), options.mode, &mut ()))
}

/// The canonical form, 12 digits. Checks the shape only (`voterId.R12`).
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is not 12 digits after normalisation.
pub fn parse(value: &str) -> Result<String, Error> {
    canonical("voterId.parse", value)
}

/// The UF of issue of a valid voter ID (`voterId.R10`). The value must be valid in permissive
/// mode (`voterId.R11`).
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) for a bad shape or a UF code outside 01-28;
/// [`ErrorKind::InvalidCheckDigit`](crate::ErrorKind::InvalidCheckDigit) for wrong check digits.
pub fn get_info(value: &str) -> Result<VoterIdInfo, Error> {
    let s = canonical("voterId.getInfo", value)?;
    let Some(uf) = VOTER_ID_UF_CODES
        .iter()
        .find_map(|(code, uf)| (*code == &s[8..10]).then_some(*uf))
    else {
        return Err(invalid_input("voterId.getInfo", "voterId.R4"));
    };
    if let Some(rule) = wrong_digit_rule(&digits(&s), Mode::Permissive, &mut ()) {
        return Err(bad_check_digit("voterId.getInfo", rule));
    }
    Ok(VoterIdInfo { uf })
}

/// A random valid voter ID (strict mode), UF 01-28. Test data only (`voterId.R14`).
#[must_use]
pub fn generate() -> String {
    let mut d = random::digits(8);
    let uf = 1 + random::below(28);
    d.extend([uf / 10, uf % 10]);
    let sp_or_mg = is_sp_or_mg(&d);
    for sum in [sum1, sum2] {
        let r = sum(&mut (), &d) % 11;
        d.push(strict_digit(&mut (), r, sp_or_mg));
    }
    text(&d)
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
    fn generated_values_are_valid_in_strict_mode() {
        let strict = IsValidOptions { mode: Mode::Strict };
        for _ in 0..200 {
            assert!(is_valid_with(&generate(), strict));
        }
    }

    #[test]
    fn parse_is_canonical() {
        assert_eq!(parse("1023 4567 0388").unwrap(), "102345670388");
    }

    #[test]
    fn get_info_gives_the_uf_of_issue() {
        assert_eq!(get_info("102345670388").unwrap().uf, "RJ");
        assert_eq!(get_info("102345672887").unwrap().uf, "Exterior");
        assert_eq!(
            get_info("102345670389"),
            Err(bad_check_digit("voterId.getInfo", "voterId.R6"))
        );
        assert_eq!(
            get_info("100000290000"),
            Err(invalid_input("voterId.getInfo", "voterId.R4"))
        );
    }
}
