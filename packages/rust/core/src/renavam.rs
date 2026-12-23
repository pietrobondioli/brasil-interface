//! RENAVAM: 11 digits, the last one is the check digit (`renavam.R1`-`renavam.R8`).
//!
//! A 9-digit value is a historical code. It is padded with `00` on the left (`renavam.R3`).
//!
//! ```
//! use brasil_interface::renavam;
//! assert!(renavam::is_valid("00000000000"));
//! ```

use crate::check::{digits, text, weighted};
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

/// The check digit: `(s * 10) mod 11`, with remainder 10 giving 0 (`renavam.R6`).
fn check_digit(d: &[u32]) -> u32 {
    match (weighted(d, &WEIGHTS) * 10) % 11 {
        10 => 0,
        r => r,
    }
}

/// Whether `value` is a RENAVAM with a valid check digit (`renavam.R1`-`renavam.R7`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    canonical("renavam.isValid", value).is_ok_and(|s| {
        let d = digits(&s);
        d.get(10) == Some(&check_digit(&d))
    })
}

/// A random valid RENAVAM, 11 digits. Test data only (`renavam.R8`).
#[must_use]
pub fn generate() -> String {
    let mut d = random::digits(10);
    d.push(check_digit(&d));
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
        assert_eq!(check_digit(&[0, 0, 0, 0, 0, 0, 0, 0, 0, 6]), 0);
        assert_eq!(check_digit(&[0, 0, 0, 0, 0, 0, 0, 0, 0, 1]), 9);
        assert!(is_valid("00000000019"));
    }
}
