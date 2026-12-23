//! GTIN, the barcode number: 8, 12, 13 or 14 digits, the last one a check digit (`gtin.R1`-`gtin.R5`).
//!
//! ```
//! use brasil_interface::gtin;
//! assert!(gtin::is_valid("4006381333931"));
//! assert_eq!(gtin::get_info("04006381333931").unwrap().r#type, "GTIN-14");
//! ```

use crate::Error;
use crate::check::digits;
use crate::error::bad_check_digit;
use crate::norm::canonical;

const SEPARATORS: [char; 1] = [' '];
const LENGTHS: [usize; 4] = [8, 12, 13, 14];

/// The parts of a GTIN, as [`get_info`] returns them.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct GtinInfo {
    /// `GTIN-8`, `GTIN-12`, `GTIN-13` or `GTIN-14`, by length (`gtin.R5`).
    pub r#type: String,
    /// The canonical digits (`gtin.R5`).
    pub value: String,
    /// The check digit, as text (`gtin.R5`).
    pub check_digit: String,
}

/// Whether the last digit is the check digit of the others: weights 3 and 1 from the right, then
/// `(10 - S mod 10) mod 10`, so a zero sum gives 0 (`gtin.R2`, `gtin.R3`).
fn check_ok(d: &[u32]) -> bool {
    d.split_last().is_some_and(|(last, data)| {
        let sum: u32 = data
            .iter()
            .rev()
            .zip([3, 1].into_iter().cycle())
            .map(|(v, w)| v * w)
            .sum();
        (10 - sum % 10) % 10 == *last
    })
}

/// Whether `value` is a GTIN with 8, 12, 13 or 14 digits and the right check digit (`gtin.R1`,
/// `gtin.R3`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    canonical(
        "gtin.isValid",
        value,
        &SEPARATORS,
        false,
        &LENGTHS,
        "gtin.R1",
    )
    .is_ok_and(|s| check_ok(&digits(&s)))
}

/// The type, canonical value and check digit of a valid GTIN.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) for a wrong length (`gtin.R1`), and
/// [`ErrorKind::InvalidCheckDigit`](crate::ErrorKind::InvalidCheckDigit) for a wrong check digit
/// (`gtin.R3`).
pub fn get_info(value: &str) -> Result<GtinInfo, Error> {
    let s = canonical(
        "gtin.getInfo",
        value,
        &SEPARATORS,
        false,
        &LENGTHS,
        "gtin.R1",
    )?;
    if !check_ok(&digits(&s)) {
        return Err(bad_check_digit("gtin.getInfo", "gtin.R3"));
    }
    Ok(GtinInfo {
        r#type: format!("GTIN-{}", s.len()),
        check_digit: s.chars().skip(s.len() - 1).collect(),
        value: s,
    })
}
