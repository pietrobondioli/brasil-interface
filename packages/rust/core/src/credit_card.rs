//! Credit card number (PAN): 12 to 19 digits whose last digit passes the Luhn check
//! (`creditCard.R1`-`creditCard.R7`). No brand, BIN or issuer check (`creditCard.R6`).
//!
//! ```
//! use brasil_interface::credit_card;
//! assert!(credit_card::is_valid("4242 4242 4242 4242"));
//! assert!(!credit_card::is_valid("4242-4242-4242-4242"));
//! ```

use crate::check::{digits, mod10};
use crate::norm::canonical;

const SEPARATORS: [char; 1] = [' '];
const LENGTHS: [usize; 8] = [12, 13, 14, 15, 16, 17, 18, 19];

/// Whether `value` is a card number of 12 to 19 digits that passes the Luhn check
/// (`creditCard.R1`-`creditCard.R4`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    canonical(
        "creditCard.isValid",
        value,
        &SEPARATORS,
        false,
        &LENGTHS,
        "creditCard.R1",
    )
    .is_ok_and(|s| luhn_ok(&digits(&s)))
}

/// The Luhn check (`creditCard.R3`, `creditCard.R4`). Luhn doubles every second digit from the
/// right, and the check digit has weight 1. `mod10` of the digits before it doubles from the right
/// in the same way, so it gives the check digit.
fn luhn_ok(d: &[u32]) -> bool {
    d.split_last()
        .is_some_and(|(last, body)| *last == mod10(body))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn length_is_12_to_19_digits() {
        assert!(is_valid("424242424242"));
        assert!(!is_valid("42424242424"));
        assert!(is_valid("4242424242424242428"));
        assert!(!is_valid("42424242424242424242"));
        assert!(!is_valid(""));
    }

    #[test]
    fn only_the_space_separates() {
        assert!(is_valid(" 4242 4242 4242 4242 "));
        assert!(!is_valid("4242-4242-4242-4242"));
        assert!(!is_valid("4242a42424242424"));
        assert!(!is_valid("\u{ff14}\u{ff12}\u{ff14}\u{ff12}424242424242"));
    }

    #[test]
    fn the_last_digit_decides() {
        assert!(is_valid("4242424242424242"));
        assert!(!is_valid("4242424242424243"));
        assert!(is_valid("0000000000000000"));
    }
}
