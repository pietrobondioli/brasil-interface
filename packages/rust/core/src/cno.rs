//! CNO, the registration of a construction work with the Receita: 12 digits, shown as
//! `XX.XXX.XXXXX/XX` (`cno.R1`-`cno.R5`).
//!
//! ```
//! use brasil_interface::cno;
//! assert!(cno::is_valid("212345678916"));
//! assert_eq!(cno::format("212345678916").unwrap(), "21.234.56789/16");
//! ```

use crate::Error;
use crate::check::{digit_is, digits, mod10_complement, weighted};
use crate::error::invalid_input;
use crate::explain::{Outcome, Recorder, Trace};
use crate::norm::{bounded, mask};

const SEPARATORS: [char; 4] = ['.', '/', '-', ' '];
const MASK: &str = "dd.ddd.ddddd/dd";
const WEIGHTS: [u32; 11] = [7, 4, 1, 8, 5, 2, 1, 6, 3, 7, 4];

/// Trim, drop the separators, then check the characters (`cno.R2`) before the length (`cno.R1`).
/// Each error names the rule that failed.
fn canonical(function: &'static str, value: &str) -> Result<String, Error> {
    let trimmed = bounded(value).ok_or_else(|| invalid_input(function, "cno.R1"))?;
    let s: String = trimmed
        .chars()
        .filter(|c| !SEPARATORS.contains(c))
        .collect();
    if !s.bytes().all(|b| b.is_ascii_digit()) {
        return Err(invalid_input(function, "cno.R2"));
    }
    if s.len() == 12 {
        Ok(s)
    } else {
        Err(invalid_input(function, "cno.R1"))
    }
}

/// The check digit (`cno.R3`) of the 12 digits `d`.
fn check_digit_ok(d: &[u32], t: &mut impl Trace) -> bool {
    let s = weighted(t, "cno.R3", 1.., d, &WEIGHTS);
    let (tens, units) = ((s / 10) % 10, s % 10);
    t.note("cno.R3", || {
        format!("tens and units of {s}: {tens} + {units} = {}", tens + units)
    });
    let dv = mod10_complement(t, "cno.R3", tens + units);
    digit_is(t, "cno.R3", d, 12, dv)
}

/// The steps of `isValid`, for `brasili explain`.
pub(crate) fn explain(value: &str, t: &mut Recorder) -> Outcome {
    let s = canonical("cno.explain", value)?;
    let ok = check_digit_ok(&digits(&s), t);
    Ok((s, ok))
}

/// Whether `value` is a CNO: 12 digits after normalisation, with its check digit (`cno.R1`-`cno.R3`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    canonical("cno.isValid", value).is_ok_and(|s| check_digit_ok(&digits(&s), &mut ()))
}

/// Mask a CNO as `XX.XXX.XXXXX/XX` (`cno.R4`). Checks the shape only.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is not 12 digits after normalisation.
pub fn format(value: &str) -> Result<String, Error> {
    Ok(mask(MASK, &canonical("cno.format", value)?))
}

/// The 12 digits without separators (`cno.R5`). Checks the shape only.
///
/// # Errors
///
/// As [`format()`].
pub fn parse(value: &str) -> Result<String, Error> {
    canonical("cno.parse", value)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn checks_the_check_digit() {
        for v in [
            "212345678916",
            "21.234.56789/16",
            " 21 234 567 891 6 ",
            "110000000014",
            "512345678907",
            "100000000030",
        ] {
            assert!(is_valid(v), "{v}");
        }
        for v in [
            "212345678917",
            "21234567891",
            "2123456789160",
            "2123456789A6",
            "",
        ] {
            assert!(!is_valid(v), "{v}");
        }
    }

    #[test]
    fn formats_and_rejects_bad_shape() {
        assert_eq!(format("21 234 567 891 6").unwrap(), "21.234.56789/16");
        assert_eq!(format("21234567891").unwrap_err().rule, "cno.R1");
        assert_eq!(format("2123456789A6").unwrap_err().rule, "cno.R2");
        assert_eq!(format("").unwrap_err().kind.as_str(), "invalid_input");
        assert_eq!(parse("21.234.56789/16").unwrap(), "212345678916");
        assert_eq!(parse("212345678917").unwrap(), "212345678917");
        assert_eq!(parse("2123456789160").unwrap_err().rule, "cno.R1");
        assert_eq!(parse(&"1".repeat(257)).unwrap_err().rule, "cno.R1");
    }

    #[test]
    fn explains_the_sum_as_tens_and_units() {
        let mut recorder = Recorder::default();
        explain("212345678916", &mut recorder).unwrap();
        let notes: Vec<String> = recorder.checks[0]
            .steps
            .iter()
            .filter_map(|step| match step {
                crate::explain::Step::Note { text, .. } => Some(text.clone()),
                _ => None,
            })
            .collect();
        assert!(notes.contains(&"tens and units of 213: 1 + 3 = 4".to_owned()));
    }
}
