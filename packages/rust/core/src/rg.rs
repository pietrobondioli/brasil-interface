//! State RG (`rg.R1`-`rg.R10`). SP, RJ and MG have a format and a check digit. Other UFs have a
//! shape only, and asking for their check digit raises `unsupported` (DEC-56).
//!
//! ```
//! use brasil_interface::rg;
//! assert_eq!(rg::is_valid("12.030.001-1", "SP"), Ok(true));
//! assert_eq!(rg::format("27998111", "MG").unwrap(), "M27998111");
//! assert_eq!(rg::is_valid("1234567890", "RS").unwrap_err().kind.as_str(), "unsupported");
//! ```

use crate::check::{digits, mod10, remainder, text, weighted};
use crate::error::{invalid_argument, invalid_input, unsupported};
use crate::explain::{Outcome, Recorder, Trace};
use crate::norm::{all_digits, bounded, mask};
use crate::{Error, random, uf};

const SEPARATORS: [char; 3] = ['.', '-', ' '];
const SP_MASK: &str = "dd.ddd.ddd-d";
const RJ_MASK: &str = "d.ddd.ddd-d";
const SP_WEIGHTS: [u32; 8] = [2, 3, 4, 5, 6, 7, 8, 9];

/// The UFs with a check digit. Any other UF has no rule (`None` in the functions below).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Rule {
    Sp,
    Rj,
    Mg,
}

/// Options for [`is_valid_with`]. The default checks the check digit (DEC-101).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct IsValidOptions {
    /// Check the check digit. For a UF other than SP, RJ and MG this raises `unsupported` (`rg.R9`).
    pub check_digit: bool,
}

impl Default for IsValidOptions {
    fn default() -> Self {
        Self { check_digit: true }
    }
}

/// Options for [`generate_with`]. The default picks SP, RJ or MG at random, unmasked.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct GenerateOptions {
    /// The UF to generate for: SP, RJ or MG (`rg.R10`). `None` picks one at random.
    pub uf: Option<String>,
    /// Return the display mask. MG has none.
    pub formatted: bool,
}

/// The rule of a UF, after the UF is trimmed, folded and checked against the 27 codes (`rg.R1`).
fn uf_rule(function: &'static str, uf: &str) -> Result<Option<Rule>, Error> {
    let code = uf::canonical(function, uf)
        .map_err(|e| invalid_argument(function, "uf", "rg.R1", e.message))?;
    Ok(match code {
        "SP" => Some(Rule::Sp),
        "RJ" => Some(Rule::Rj),
        "MG" => Some(Rule::Mg),
        _ => None,
    })
}

/// The value trimmed, without `.`, `-` and spaces, with ASCII letters upper-cased (`rg.R1`).
/// `None` when it is over the cap (C-NORM-8).
fn fold(value: &str) -> Option<String> {
    bounded(value).map(|v| {
        v.chars()
            .filter(|c| !SEPARATORS.contains(c))
            .map(|c| c.to_ascii_uppercase())
            .collect()
    })
}

/// Eight digits and one check character, a digit or `X` (`rg.R2`). Byte slices, so no index can fail.
fn sp_shape(s: &str) -> bool {
    match s.as_bytes() {
        [body @ .., last] => {
            body.len() == 8
                && body.iter().all(u8::is_ascii_digit)
                && (last.is_ascii_digit() || *last == b'X')
        }
        [] => false,
    }
}

/// The SP check character of the eight digits `d` (`rg.R3`): `11 - (sum mod 11)`, with 11 giving
/// `0` and 10 giving `X`.
fn sp_check(d: &[u32], t: &mut impl Trace) -> char {
    let sum = weighted(t, "rg.R3", 1.., d, &SP_WEIGHTS);
    let r = remainder(t, "rg.R3", sum, 11);
    let check = (11 - r) % 11;
    let written = char::from_digit(check, 10).unwrap_or('X');
    t.note("rg.R3", || match r {
        0 => "11 - 0 = 11, written 0".to_owned(),
        1 => "11 - 1 = 10, written X".to_owned(),
        _ => format!("11 - {r} = {check}"),
    });
    written
}

/// The check character of a canonical value (`rg.R3`, `rg.R5`, `rg.R7`).
fn check_ok(rule: Rule, s: &str, t: &mut impl Trace) -> bool {
    match rule {
        Rule::Sp => {
            let (body, _) = s.split_at(8);
            let expected = sp_check(&digits(body), t);
            t.digit("rg.R3", [9], [expected], s.ends_with(expected))
        }
        Rule::Rj => rj_check_ok("rg.R5", 1, &digits(s), t),
        // Position 1 is the `M`.
        Rule::Mg => rj_check_ok("rg.R7", 2, &digits(s), t),
    }
}

/// Exactly `n` ASCII digits (`rg.R4`, `rg.R6`).
fn digits_only(s: &str, n: usize) -> bool {
    s.len() == n && all_digits(s)
}

/// The check digit of the eight digits `d`, the first at position `from`: the mod-10 digit of the
/// first seven.
fn rj_check_ok(rule: &'static str, from: usize, d: &[u32], t: &mut impl Trace) -> bool {
    d.split_last().is_some_and(|(last, body)| {
        let expected = mod10(t, rule, from.., body);
        t.digit(rule, [from + 7], [expected], *last == expected)
    })
}

/// SP: eight digits and a check character (`rg.R2`).
fn sp(function: &'static str, value: &str) -> Result<String, Error> {
    fold(value)
        .filter(|s| sp_shape(s))
        .ok_or_else(|| invalid_input(function, "rg.R2"))
}

/// RJ: eight digits, the last one a check digit (`rg.R4`).
fn rj(function: &'static str, value: &str) -> Result<String, Error> {
    fold(value)
        .filter(|s| digits_only(s, 8))
        .ok_or_else(|| invalid_input(function, "rg.R4"))
}

/// MG: an optional `M`, then eight digits (`rg.R6`). The canonical form has the `M`.
fn mg(function: &'static str, value: &str) -> Result<String, Error> {
    let s = fold(value).ok_or_else(|| invalid_input(function, "rg.R6"))?;
    let number = s.strip_prefix('M').unwrap_or(&s);
    if !digits_only(number, 8) {
        return Err(invalid_input(function, "rg.R6"));
    }
    Ok(format!("M{number}"))
}

/// Another UF: a non-empty run of ASCII letters and digits, no length rule (`rg.R8`).
fn other(function: &'static str, value: &str) -> Result<String, Error> {
    fold(value)
        .filter(|s| !s.is_empty() && s.bytes().all(|b| b.is_ascii_alphanumeric()))
        .ok_or_else(|| invalid_input(function, "rg.R8"))
}

/// The canonical value of `value` for `rule`. Checks the shape only.
fn canonical(function: &'static str, rule: Option<Rule>, value: &str) -> Result<String, Error> {
    match rule {
        Some(Rule::Sp) => sp(function, value),
        Some(Rule::Rj) => rj(function, value),
        Some(Rule::Mg) => mg(function, value),
        None => other(function, value),
    }
}

/// The display mask of `rule`. MG and other UFs have none.
fn mask_of(rule: Option<Rule>, s: &str) -> String {
    match rule {
        Some(Rule::Sp) => mask(SP_MASK, s),
        Some(Rule::Rj) => mask(RJ_MASK, s),
        Some(Rule::Mg) | None => s.to_owned(),
    }
}

/// A random canonical value of `rule` with its check digit. Test data only.
fn sample(rule: Rule) -> String {
    match rule {
        Rule::Sp => {
            let d = random::digits(8);
            format!("{}{}", text(&d), sp_check(&d, &mut ()))
        }
        Rule::Rj => {
            let d = random::digits(7);
            format!("{}{}", text(&d), mod10(&mut (), "rg.R5", 1.., &d))
        }
        Rule::Mg => format!("M{}", sample(Rule::Rj)),
    }
}

/// Whether `value` has the shape of an RG of `uf` and, for SP, RJ and MG, its check digit (`rg.R1`-`rg.R9`).
///
/// # Errors
///
/// [`ErrorKind::InvalidArgument`](crate::ErrorKind::InvalidArgument) when `uf` is not one of the 27 codes;
/// [`ErrorKind::Unsupported`](crate::ErrorKind::Unsupported) when the check digit is asked for another UF.
/// A bad value is not an error: it gives `false`.
pub fn is_valid(value: &str, uf: &str) -> Result<bool, Error> {
    is_valid_with(value, uf, IsValidOptions::default())
}

/// [`is_valid`] with options.
///
/// # Errors
///
/// As [`is_valid`].
pub fn is_valid_with(value: &str, uf: &str, options: IsValidOptions) -> Result<bool, Error> {
    let rule = uf_rule("rg.isValid", uf)?;
    let check = if options.check_digit {
        Some(require_rule("rg.isValid", rule)?)
    } else {
        None
    };
    Ok(canonical("rg.isValid", rule, value)
        .is_ok_and(|s| check.is_none_or(|rule| check_ok(rule, &s, &mut ()))))
}

/// The rule of a UF whose check digit is written; any other UF is refused (`rg.R9`).
fn require_rule(function: &'static str, rule: Option<Rule>) -> Result<Rule, Error> {
    let message = "the check digit is not written for this UF";
    rule.ok_or_else(|| unsupported(function, "rg.R9", message))
}

/// The steps of `isValid`, for `brasili explain`.
pub(crate) fn explain(value: &str, uf: &str, t: &mut Recorder) -> Outcome {
    let rule = uf_rule("rg.explain", uf)?;
    let check = require_rule("rg.explain", rule)?;
    let s = canonical("rg.explain", rule, value)?;
    let ok = check_ok(check, &s, t);
    Ok((s, ok))
}

/// The display form of the RG of `uf`: SP `dd.ddd.ddd-d`, RJ `d.ddd.ddd-d`, MG unmasked. Checks
/// the shape only (`rg.R2`, `rg.R4`, `rg.R6`, `rg.R8`).
///
/// # Errors
///
/// [`ErrorKind::InvalidArgument`](crate::ErrorKind::InvalidArgument) for an unknown UF;
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) for a value of the wrong shape.
pub fn format(value: &str, uf: &str) -> Result<String, Error> {
    let rule = uf_rule("rg.format", uf)?;
    Ok(mask_of(rule, &canonical("rg.format", rule, value)?))
}

/// The canonical form of the RG of `uf`, without separators. Checks the shape only.
///
/// # Errors
///
/// As [`format()`].
pub fn parse(value: &str, uf: &str) -> Result<String, Error> {
    canonical("rg.parse", uf_rule("rg.parse", uf)?, value)
}

/// A random RG of SP, RJ or MG, unmasked. Test data only (`rg.R10`).
///
/// # Errors
///
/// Never in practice: the choice is always one of the three UFs with a rule.
pub fn generate() -> Result<String, Error> {
    generate_with(GenerateOptions::default())
}

/// [`generate`] with options (`rg.R10`). Test data only: the value may belong to a real person.
///
/// # Errors
///
/// [`ErrorKind::InvalidArgument`](crate::ErrorKind::InvalidArgument) when `uf` is not one of the 27
/// codes; [`ErrorKind::Unsupported`](crate::ErrorKind::Unsupported) when `uf` is not SP, RJ or MG.
pub fn generate_with(options: GenerateOptions) -> Result<String, Error> {
    let GenerateOptions { uf, formatted } = options;
    let rule = match uf.as_deref() {
        None => match random::below(3) {
            0 => Rule::Sp,
            1 => Rule::Rj,
            _ => Rule::Mg,
        },
        Some(uf) => uf_rule("rg.generate", uf)?.ok_or_else(|| {
            unsupported(
                "rg.generate",
                "rg.R10",
                "only SP, RJ and MG can be generated",
            )
        })?,
    };
    let value = sample(rule);
    Ok(if formatted {
        mask_of(Some(rule), &value)
    } else {
        value
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn no_check(value: &str, uf: &str) -> Result<bool, Error> {
        is_valid_with(value, uf, IsValidOptions { check_digit: false })
    }

    #[test]
    fn sp_has_a_check_character() {
        for v in [
            "12.030.001-1",
            "24.598.973-0",
            "24.598.981-X",
            "24.598.981-x",
            "12.345.678-2",
            "11.111.111-0",
        ] {
            assert_eq!(is_valid(v, "SP"), Ok(true), "{v}");
        }
        for v in ["24.598.981-1", "12.030.001-2"] {
            assert_eq!(is_valid(v, "SP"), Ok(false), "{v}");
            assert_eq!(no_check(v, "SP"), Ok(true), "{v}");
        }
    }

    #[test]
    fn sp_shape_is_checked_before_the_check_digit() {
        for v in [
            "",
            "12030001",
            "1203000111",
            "12030001A",
            "1203000é1",
            "120300011/",
            "24.598.98X-1",
        ] {
            let error = format(v, "SP").unwrap_err();
            assert_eq!(error.kind.as_str(), "invalid_input", "{v}");
            assert_eq!(error.rule, "rg.R2", "{v}");
            assert_eq!(is_valid(v, "SP"), Ok(false), "{v}");
        }
    }

    #[test]
    fn rj_has_a_check_digit() {
        for v in ["2.799.811-1", "1.234.567-4", "27998111", " 2799811-1 "] {
            assert_eq!(is_valid(v, "RJ"), Ok(true), "{v}");
        }
        assert_eq!(is_valid("2.799.811-2", "RJ"), Ok(false));
        assert_eq!(no_check("2.799.811-2", "RJ"), Ok(true));
        assert_eq!(format("2.799.811", "RJ").unwrap_err().rule, "rg.R4");
        assert_eq!(parse("2.799.811-1", "RJ").unwrap(), "27998111");
    }

    #[test]
    fn mg_takes_an_optional_m_and_checks_the_digits() {
        for v in ["M27998111", "m27998111", "27998111"] {
            assert_eq!(is_valid(v, "MG"), Ok(true), "{v}");
        }
        assert_eq!(is_valid("M27998112", "MG"), Ok(false));
        assert_eq!(no_check("M27998112", "MG"), Ok(true));
        for v in ["M2799811", "MM27998111", ""] {
            assert_eq!(parse(v, "MG").unwrap_err().rule, "rg.R6", "{v}");
        }
        assert_eq!(format("27998111", "MG").unwrap(), "M27998111");
        assert_eq!(parse("27998111", "MG").unwrap(), "M27998111");
    }

    #[test]
    fn other_ufs_are_shape_only_and_refuse_the_check_digit() {
        assert_eq!(
            is_valid("1234567890", "RS").unwrap_err().kind.as_str(),
            "unsupported"
        );
        assert_eq!(no_check("1234567890", "RS"), Ok(true));
        for v in ["", "12/3", "12!"] {
            assert_eq!(no_check(v, "RS"), Ok(false), "{v}");
        }
        assert_eq!(format("ab-12", "rs").unwrap(), "AB12");
        assert_eq!(parse(" ab 12 ", "RS").unwrap(), "AB12");
        let error = format("", "RS").unwrap_err();
        assert_eq!(
            (error.kind.as_str(), error.rule),
            ("invalid_input", "rg.R8")
        );
    }

    #[test]
    fn an_over_long_value_is_not_a_value() {
        let long = "1".repeat(257);
        assert_eq!(format(&long, "SP").unwrap_err().rule, "rg.R2");
        assert_eq!(parse(&long, "RS").unwrap_err().rule, "rg.R8");
        assert_eq!(parse(&long, "MG").unwrap_err().rule, "rg.R6");
        assert_eq!(is_valid(&long, "RJ"), Ok(false));
    }

    #[test]
    fn the_uf_is_checked_first() {
        for error in [
            is_valid("", "XX").unwrap_err(),
            format("", "XX").unwrap_err(),
            parse("", "XX").unwrap_err(),
            generate_with(GenerateOptions {
                uf: Some("XX".to_owned()),
                formatted: false,
            })
            .unwrap_err(),
        ] {
            assert_eq!(error.kind.as_str(), "invalid_argument");
            assert_eq!((error.field, error.rule), (Some("uf"), "rg.R1"));
        }
        assert_eq!(is_valid("", "SP"), Ok(false));
    }

    #[test]
    fn check_digit_defaults_to_true() {
        assert!(IsValidOptions::default().check_digit);
        assert_eq!(is_valid("1234567890", "RS").unwrap_err().rule, "rg.R9");
    }

    #[test]
    fn formats_each_uf_and_masks_the_right_way() {
        assert_eq!(format("120300011", "SP").unwrap(), "12.030.001-1");
        assert_eq!(format("24.598.981-x", "SP").unwrap(), "24.598.981-X");
        assert_eq!(format("2799811-1", "RJ").unwrap(), "2.799.811-1");
        assert_eq!(format("1234567890", "RS").unwrap(), "1234567890");
    }

    #[test]
    fn generates_valid_values_for_each_uf() {
        for _ in 0..200 {
            for (uf, formatted) in [
                ("SP", false),
                ("SP", true),
                ("RJ", false),
                ("RJ", true),
                ("MG", false),
                ("MG", true),
            ] {
                let value = generate_with(GenerateOptions {
                    uf: Some(uf.to_owned()),
                    formatted,
                })
                .unwrap();
                assert_eq!(is_valid(&value, uf), Ok(true), "{uf} {value}");
            }
        }
    }

    #[test]
    fn generate_without_a_uf_picks_one_of_the_three() {
        for _ in 0..200 {
            let value = generate().unwrap();
            assert!(
                ["SP", "RJ", "MG"]
                    .iter()
                    .any(|uf| is_valid(&value, uf) == Ok(true)),
                "{value}"
            );
            let masked = generate_with(GenerateOptions {
                uf: None,
                formatted: true,
            })
            .unwrap();
            assert!(
                ["SP", "RJ", "MG"]
                    .iter()
                    .any(|uf| is_valid(&masked, uf) == Ok(true)),
                "{masked}"
            );
        }
    }

    #[test]
    fn generate_refuses_the_other_ufs() {
        let error = generate_with(GenerateOptions {
            uf: Some("RS".to_owned()),
            formatted: false,
        })
        .unwrap_err();
        assert_eq!((error.kind.as_str(), error.rule), ("unsupported", "rg.R10"));
    }

    #[test]
    fn an_unspecified_uf_draws_each_of_the_three_rules() {
        let (mut mg, mut sp, mut rj) = (false, false, false);
        for _ in 0..300 {
            let value = generate().unwrap_or_default();
            // An SP value always passes the SP check, and an RJ value always passes the RJ one.
            // A value that passes only one of them can come from that rule alone.
            let sp_ok = is_valid(&value, "SP") == Ok(true);
            let rj_ok = is_valid(&value, "RJ") == Ok(true);
            mg |= value.starts_with('M');
            sp |= sp_ok && !rj_ok;
            rj |= rj_ok && !sp_ok;
        }
        assert!(mg && sp && rj);
    }
}
