//! RENAVAM: 11 digits, the last one is the check digit (`renavam.R1`-`renavam.R8`).
//!
//! A 9-digit value is a historical code. It is padded with `00` on the left (`renavam.R3`).
//!
//! ```
//! use brasil_interface::renavam;
//! assert!(renavam::is_valid("00000000000"));
//! ```

use crate::check::{digit_is, digits, remainder, ten_is_zero, text, weighted};
use crate::explain::{Outcome, Recorder, Trace};
use crate::norm::Shape;
use crate::norm::canonical as normalise;
use crate::{Error, random};

const SHAPE: Shape = Shape {
    separators: &[' '],
    alnum: false,
    lengths: &[9, 11],
    rule: "renavam.R1",
    steps: None,
};
const WEIGHTS: [u32; 10] = [3, 2, 9, 8, 7, 6, 5, 4, 3, 2];

/// Normalise, then pad a 9-digit value to 11 (`renavam.R3`).
fn canonical(function: &'static str, value: &str) -> Result<String, Error> {
    let s = normalise(function, value, &SHAPE)?;
    Ok(if s.len() == 9 { format!("00{s}") } else { s })
}

/// Digit 11 (`renavam.R5`, `renavam.R6`). Reads the first ten digits of `d`.
fn check_digit(d: &[u32], t: &mut impl Trace) -> u32 {
    let sum = weighted(t, "renavam.R5", 1.., d, &WEIGHTS);
    t.note("renavam.R6", || format!("{sum} x 10 = {}", sum * 10));
    let r = remainder(t, "renavam.R6", sum * 10, 11);
    ten_is_zero(t, "renavam.R6", r)
}

fn holds(d: &[u32], t: &mut impl Trace) -> bool {
    let expected = check_digit(d, t);
    digit_is(t, "renavam.R7", d, 11, expected)
}

/// The steps of `isValid`, for `brasili explain`.
pub(crate) fn explain(value: &str, t: &mut Recorder) -> Outcome {
    let s = canonical("renavam.explain", value)?;
    let ok = holds(&digits(&s), t);
    Ok((s, ok))
}

/// Whether `value` is a RENAVAM with a valid check digit (`renavam.R1`-`renavam.R7`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    canonical("renavam.isValid", value).is_ok_and(|s| holds(&digits(&s), &mut ()))
}

/// A random valid RENAVAM, 11 digits. Test data only (`renavam.R8`).
#[must_use]
pub fn generate() -> String {
    let mut d = random::digits(10);
    d.push(check_digit(&d, &mut ()));
    text(&d)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn accepts_padded_and_full_values() {
        assert!(is_valid("00000000000"));
        assert!(is_valid("123456789"));
        assert!(is_valid("12345678900"));
        assert!(is_valid(&generate()));
    }

    #[test]
    fn rejects_bad_check_digit_and_lengths() {
        assert!(!is_valid("00000000001"));
        assert!(!is_valid("00000000009"));
        assert!(!is_valid("0000000000"));
        assert!(!is_valid("000000000000"));
    }

    #[test]
    fn remainder_ten_gives_zero_and_others_pass_through() {
        assert_eq!(check_digit(&[0, 0, 0, 0, 0, 0, 0, 0, 0, 6], &mut ()), 0);
        assert_eq!(check_digit(&[0, 0, 0, 0, 0, 0, 0, 0, 0, 1], &mut ()), 9);
        assert!(is_valid("00000000019"));
    }
}
