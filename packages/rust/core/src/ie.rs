//! State registration (inscrição estadual), SP only so far (`ie.R1`-`ie.R9`).
//!
//! Every function but `generate` takes the UF. A UF with no written rules gives [`ErrorKind::Unsupported`],
//! whatever the value.
//!
//! ```
//! use brasil_interface::ie;
//! assert_eq!(ie::is_valid("110.042.490.114", "SP"), Ok(true));
//! assert_eq!(ie::format("P011004243002", "sp").unwrap(), "P-01100424.3/002");
//! assert_eq!(ie::is_valid("110.042.490.114", "MG").unwrap_err().kind.as_str(), "unsupported");
//! ```

use crate::check::{digit_is, digits, remainder, ten_is_zero, text, weighted};
use crate::error::{invalid_input, unsupported};
use crate::explain::{Outcome, Recorder, Trace};
use crate::norm::{Shape, all_digits, canonical, mask};
use crate::uf;
use crate::{Error, ErrorKind, random};

const SHAPE: Shape = Shape {
    separators: &['.', '-', '/', ' '],
    alnum: true,
    lengths: &[12, 13],
    rule: "ie.R2",
    steps: None,
};
const COMMERCIAL_MASK: &str = "ddd.ddd.ddd.ddd";
const W1: [u32; 8] = [1, 3, 4, 5, 6, 7, 8, 10];
const W2: [u32; 11] = [3, 2, 10, 9, 8, 7, 6, 5, 4, 3, 2];

/// How strictly the variants are read. For SP both modes give the same answer (`ie.R8`).
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub enum Mode {
    /// Every variant in circulation.
    #[default]
    Permissive,
    /// Only the variants issued today.
    Strict,
}

/// Options for [`is_valid_with`]. The default is [`Mode::Permissive`].
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct IsValidOptions {
    /// The variant mode.
    pub mode: Mode,
}

/// The UF check every SP function runs first (`ie.R1`): a code that is not one of the 27 is `invalid_argument`,
/// one of the other 26 is `unsupported`.
fn require_sp(function: &'static str, uf: &str) -> Result<(), Error> {
    // The UF comes before the value (C-SIG-12).
    if uf::canonical(function, uf)? == "SP" {
        Ok(())
    } else {
        Err(unsupported(function, "ie.R1", "only SP has rules"))
    }
}

/// The canonical SP registration: 12 digits, or `P` and 12 digits (`ie.R2`).
fn normalise(function: &'static str, value: &str, uf: &str) -> Result<String, Error> {
    require_sp(function, uf)?;
    let s = canonical(function, value, &SHAPE)?;
    let number = s.strip_prefix('P').unwrap_or(&s);
    if number.len() == 12 && all_digits(number) {
        Ok(s)
    } else {
        Err(invalid_input(function, "ie.R2"))
    }
}

/// The check digit of the digits `d` with these weights: remainder 10 gives 0 (`ie.R3`-`ie.R5`).
/// `from` is the position of the first one.
fn digit(t: &mut impl Trace, rule: &'static str, from: usize, d: &[u32], weights: &[u32]) -> u32 {
    let sum = weighted(t, rule, from.., d, weights);
    let r = remainder(t, rule, sum, 11);
    ten_is_zero(t, rule, r)
}

/// Both check digits of a commercial value (`ie.R3`, `ie.R4`), or the one of a rural value, which
/// starts with `P` (`ie.R5`).
fn holds(s: &str, t: &mut impl Trace) -> bool {
    let d = digits(s);
    if s.starts_with('P') {
        // `d` has no `P`, so position 2 of the value is its first digit.
        let expected = digit(t, "ie.R5", 2, &d, &W1);
        let ok = d.get(8) == Some(&expected);
        return t.digit("ie.R5", [10], [expected], ok);
    }
    let dv1 = digit(t, "ie.R3", 1, &d, &W1);
    let first = digit_is(t, "ie.R3", &d, 9, dv1);
    let dv2 = digit(t, "ie.R4", 1, &d, &W2);
    digit_is(t, "ie.R4", &d, 12, dv2) && first
}

/// The steps of `isValid`, for `brasili explain`.
pub(crate) fn explain(value: &str, uf: &str, t: &mut Recorder) -> Outcome {
    let s = normalise("ie.explain", value, uf)?;
    let ok = holds(&s, t);
    Ok((s, ok))
}

/// Whether `value` is a state registration of `uf` with valid check digits (`ie.R2`-`ie.R5`).
///
/// # Errors
///
/// [`ErrorKind::InvalidArgument`] when `uf` is not one of the 27 codes; [`ErrorKind::Unsupported`] when its
/// rules are not written yet. A bad value is not an error: it gives `false`.
pub fn is_valid(value: &str, uf: &str) -> Result<bool, Error> {
    is_valid_with(value, uf, IsValidOptions::default())
}

/// [`is_valid`] with options.
///
/// # Errors
///
/// As [`is_valid`].
pub fn is_valid_with(value: &str, uf: &str, options: IsValidOptions) -> Result<bool, Error> {
    // Both SP variants are current, so the modes do not differ (R8).
    let IsValidOptions { mode: _ } = options;
    let s = match normalise("ie.isValid", value, uf) {
        Ok(s) => s,
        Err(error) if error.kind == ErrorKind::InvalidInput => return Ok(false),
        Err(error) => return Err(error),
    };
    Ok(holds(&s, &mut ()))
}

/// The display form: `110.042.490.114` or `P-01100424.3/002`. Checks the shape only (`ie.R7`).
///
/// # Errors
///
/// [`ErrorKind::InvalidArgument`] and [`ErrorKind::Unsupported`] for the UF, as [`is_valid`];
/// [`ErrorKind::InvalidInput`] when the value has another shape.
pub fn format(value: &str, uf: &str) -> Result<String, Error> {
    let s = normalise("ie.format", value, uf)?;
    let pattern = if s.starts_with('P') {
        "d-dddddddd.d/ddd"
    } else {
        COMMERCIAL_MASK
    };
    Ok(mask(pattern, &s))
}

/// The canonical form, without separators. Checks the shape only (`ie.R6`).
///
/// # Errors
///
/// As [`format()`].
pub fn parse(value: &str, uf: &str) -> Result<String, Error> {
    normalise("ie.parse", value, uf)
}

/// Options for [`generate_with`]. The default draws a supported UF and gives 12 digits.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct GenerateOptions {
    /// The UF to generate for (`ie.R10`). `None` draws a supported UF (SP today).
    pub uf: Option<String>,
    /// Return the masked form `ddd.ddd.ddd.ddd`.
    pub formatted: bool,
}

/// A random SP registration, commercial form (`ie.R10`). Test data only: it can belong to a real company.
///
/// # Errors
///
/// As [`generate_with`].
pub fn generate() -> Result<String, Error> {
    generate_with(GenerateOptions::default())
}

/// [`generate`] with options. The UF, when given, is checked first.
///
/// # Errors
///
/// [`ErrorKind::InvalidArgument`] for a `uf` that is not one of the 27 codes; [`ErrorKind::Unsupported`] for one
/// of the other 26.
pub fn generate_with(options: GenerateOptions) -> Result<String, Error> {
    let GenerateOptions { uf, formatted } = options;
    if let Some(uf) = uf {
        require_sp("ie.generate", &uf)?;
    }
    let mut d = random::digits(8);
    let dv1 = digit(&mut (), "ie.R3", 1, &d, &W1);
    d.push(dv1);
    d.extend(random::digits(2));
    let dv2 = digit(&mut (), "ie.R4", 1, &d, &W2);
    d.push(dv2);
    let s = text(&d);
    Ok(if formatted {
        mask(COMMERCIAL_MASK, &s)
    } else {
        s
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::error::invalid_argument;
    use std::collections::HashSet;

    fn with_uf(code: &str) -> GenerateOptions {
        GenerateOptions {
            uf: Some(code.to_string()),
            ..GenerateOptions::default()
        }
    }

    #[test]
    fn both_modes_accept_both_forms() {
        for mode in [Mode::Permissive, Mode::Strict] {
            for v in ["110.042.490.114", "p-01100424.3/002"] {
                assert_eq!(is_valid_with(v, "SP", IsValidOptions { mode }), Ok(true));
            }
        }
    }

    #[test]
    fn generate_sp_is_valid_for_many_draws() {
        for _ in 0..2000 {
            let v = generate_with(with_uf("SP")).unwrap();
            assert_eq!(v.len(), 12);
            assert_eq!(is_valid(&v, "SP"), Ok(true), "{v}");
        }
    }

    #[test]
    fn generate_without_uf_draws_a_supported_uf() {
        for _ in 0..200 {
            let v = generate().unwrap();
            assert_eq!(is_valid(&v, "SP"), Ok(true), "{v}");
        }
    }

    #[test]
    fn generate_varies_across_draws() {
        let seen: HashSet<String> = (0..2000)
            .map(|_| generate_with(with_uf("SP")).unwrap())
            .collect();
        assert!(seen.len() > 1990);
    }

    #[test]
    fn generate_formatted_takes_the_display_mask() {
        for _ in 0..2000 {
            let v = generate_with(GenerateOptions {
                uf: Some("sp ".to_string()),
                formatted: true,
            })
            .unwrap();
            assert_eq!(v.len(), 15);
            for (i, b) in v.bytes().enumerate() {
                let want_dot = matches!(i, 3 | 7 | 11);
                assert!(
                    if want_dot {
                        b == b'.'
                    } else {
                        b.is_ascii_digit()
                    },
                    "{v}"
                );
            }
            assert_eq!(is_valid(&v, "SP"), Ok(true), "{v}");
        }
    }

    #[test]
    fn generate_is_unsupported_for_each_uf_on_hold() {
        for code in [
            "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA",
            "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SE", "TO",
        ] {
            assert_eq!(
                generate_with(with_uf(code)),
                Err(unsupported("ie.generate", "ie.R1", "only SP has rules")),
                "{code}"
            );
        }
    }

    #[test]
    fn generate_rejects_a_code_outside_the_27() {
        for code in ["XX", "SPX", "", "S P"] {
            assert_eq!(
                generate_with(with_uf(code)),
                Err(invalid_argument(
                    "ie.generate",
                    "uf",
                    "C-NORM-9",
                    "uf is not one of the 27 codes"
                )),
                "{code}"
            );
        }
    }

    #[test]
    fn the_uf_is_checked_before_the_value() {
        assert_eq!(
            is_valid("", "XX").unwrap_err().kind.as_str(),
            "invalid_argument"
        );
        assert_eq!(parse("", "MG").unwrap_err().kind.as_str(), "unsupported");
        assert_eq!(is_valid("", "SP"), Ok(false));
        assert_eq!(
            parse("PP1004243002", "SP"),
            Err(invalid_input("ie.parse", "ie.R2"))
        );
    }
}
