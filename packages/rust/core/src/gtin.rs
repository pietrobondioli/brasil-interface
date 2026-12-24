//! GTIN, the barcode number: 8, 12, 13 or 14 digits, the last one a check digit (`gtin.R1`-`gtin.R5`).
//!
//! ```
//! use brasil_interface::gtin;
//! assert!(gtin::is_valid("4006381333931"));
//! assert_eq!(gtin::get_info("04006381333931").unwrap().r#type, "GTIN-14");
//! ```

use crate::Error;
use crate::check::{digit_is, digits, mod10_complement, weighted_from_right};
use crate::error::bad_check_digit;
use crate::explain::{Outcome, Recorder, Trace};
use crate::norm::{Shape, canonical as normalise};

const SHAPE: Shape = Shape {
    separators: &[' '],
    alnum: false,
    lengths: &[8, 12, 13, 14],
    rule: "gtin.R1",
    steps: None,
};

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

/// The check digit: the data digits weighted 3 and 1 from the right, then `(10 - S mod 10) mod 10`
/// (`gtin.R2`, `gtin.R3`).
fn check_ok(d: &[u32], t: &mut impl Trace) -> bool {
    d.split_last().is_some_and(|(_, data)| {
        let sum = weighted_from_right(t, "gtin.R2", 1.., data, [3, 1].into_iter());
        let expected = mod10_complement(t, "gtin.R3", sum);
        digit_is(t, "gtin.R3", d, d.len(), expected)
    })
}

fn canonical(function: &'static str, value: &str) -> Result<String, Error> {
    normalise(function, value, &SHAPE)
}

/// The steps of `isValid`, for `brasili explain`.
pub(crate) fn explain(value: &str, t: &mut Recorder) -> Outcome {
    let s = canonical("gtin.explain", value)?;
    let ok = check_ok(&digits(&s), t);
    Ok((s, ok))
}

/// Whether `value` is a GTIN with 8, 12, 13 or 14 digits and the right check digit (`gtin.R1`,
/// `gtin.R3`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    canonical("gtin.isValid", value).is_ok_and(|s| check_ok(&digits(&s), &mut ()))
}

/// The type, canonical value and check digit of a valid GTIN.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) for a wrong length (`gtin.R1`), and
/// [`ErrorKind::InvalidCheckDigit`](crate::ErrorKind::InvalidCheckDigit) for a wrong check digit
/// (`gtin.R3`).
pub fn get_info(value: &str) -> Result<GtinInfo, Error> {
    let s = canonical("gtin.getInfo", value)?;
    if !check_ok(&digits(&s), &mut ()) {
        return Err(bad_check_digit("gtin.getInfo", "gtin.R3"));
    }
    Ok(GtinInfo {
        r#type: format!("GTIN-{}", s.len()),
        check_digit: s.chars().skip(s.len() - 1).collect(),
        value: s,
    })
}
