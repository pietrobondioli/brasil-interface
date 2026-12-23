//! NCM, the Mercosur item code of a product: 8 digits, shown as `NNNN.NN.NN` (`ncm.R1`-`ncm.R3`).
//!
//! ```
//! use brasil_interface::ncm;
//! assert!(ncm::is_valid("0101 21 00"));
//! assert_eq!(ncm::format("01012100").unwrap(), "0101.21.00");
//! assert_eq!(ncm::parse("0101.21.00").unwrap(), "01012100");
//! ```

use crate::Error;
use crate::generated_ncm_ncm::NCM_NCM;
use crate::norm::{self, mask};

const SEPARATORS: [char; 2] = ['.', ' '];
const MASK: &str = "dddd.dd.dd";

/// Trim, drop the dots and spaces, then check that eight ASCII digits remain (`ncm.R1`).
fn canonical(function: &'static str, value: &str) -> Result<String, Error> {
    norm::canonical(function, value, &SEPARATORS, false, &[8], "ncm.R1")
}

/// Whether `value` is one of the 10,516 items of the table, after the shape check (`ncm.R2`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    canonical("ncm.isValid", value)
        .is_ok_and(|digits| NCM_NCM.iter().any(|row| *row == mask(MASK, &digits)))
}

/// Masks the item as `NNNN.NN.NN` (`ncm.R3`). Checks the shape only, not the table.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value breaks `ncm.R1`.
pub fn format(value: &str) -> Result<String, Error> {
    Ok(mask(MASK, &canonical("ncm.format", value)?))
}

/// The 8-digit canonical form (`ncm.R3`). Checks the shape only, not the table.
///
/// # Errors
///
/// As [`format()`].
pub fn parse(value: &str) -> Result<String, Error> {
    canonical("ncm.parse", value)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn checks_the_table() {
        for v in [
            "0101.21.00",
            "01012100",
            "0101 21 00",
            "01.01.21.00",
            " 9706.90.00 ",
        ] {
            assert!(is_valid(v), "{v}");
        }
        for v in [
            "0101.2",
            "0101.21",
            "0102.29.1",
            "0101.21.01",
            "0101.21.00 Ex 01",
            "0101.21.0A",
            "",
        ] {
            assert!(!is_valid(v), "{v}");
        }
        assert!(!is_valid(&"0".repeat(257)));
    }

    #[test]
    fn formats_and_parses_the_shape() {
        assert_eq!(format("01012100").unwrap(), "0101.21.00");
        assert_eq!(format("0101.21.01").unwrap(), "0101.21.01");
        assert_eq!(parse("0101.21.00").unwrap(), "01012100");
        assert_eq!(parse(" 0101 21 00 ").unwrap(), "01012100");
    }

    #[test]
    fn names_the_rule_a_bad_value_breaks() {
        for v in [
            "0101.21",
            "0101-21.00",
            "0101.21.0A",
            "",
            "0101.21.00 Ex 01",
        ] {
            assert_eq!(format(v).unwrap_err().rule, "ncm.R1", "{v}");
            assert_eq!(parse(v).unwrap_err().kind.as_str(), "invalid_input", "{v}");
        }
        assert_eq!(parse(&"0".repeat(257)).unwrap_err().rule, "ncm.R1");
    }
}
