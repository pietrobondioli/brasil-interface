//! NCM, the Mercosur item code of a product: 8 digits, shown as `NNNN.NN.NN` (`ncm.R1`-`ncm.R3`).
//!
//! ```
//! use brasil_interface::ncm;
//! assert!(ncm::is_valid("0101 21 00"));
//! assert_eq!(ncm::format("01012100").unwrap(), "0101.21.00");
//! assert_eq!(ncm::parse("0101.21.00").unwrap(), "01012100");
//! ```

use crate::Error;
use crate::error::invalid_input;
use std::collections::HashSet;
use std::sync::OnceLock;

use crate::generated_ncm_ncm::NCM_NCM;
use crate::norm::{self, Shape, bounded, mask};

const SHAPE: Shape = Shape {
    separators: &['.', ' '],
    alnum: false,
    lengths: &[8],
    rule: "ncm.R1",
    steps: None,
};
const MASK: &str = "dddd.dd.dd";
/// The printed places of the dots of NNNN.NN.NN, in characters (DEC-244).
const PRINTED_DOTS: [usize; 2] = [4, 7];
const CODE_LENGTH: usize = 8;

/// Whether a dot of a complete code is outside its printed places (`ncm.R3`, DEC-244). A complete code has eight
/// characters once the spaces and dots are removed; another length is judged by its length (`ncm.R1`).
fn dot_out_of_place(value: &str) -> bool {
    let Some(text) = bounded(value) else {
        return false;
    };
    let chars: Vec<char> = text.chars().filter(|&c| c != ' ').collect();
    let dots: Vec<usize> = chars
        .iter()
        .enumerate()
        .filter(|&(_, &c)| c == '.')
        .map(|(i, _)| i)
        .collect();
    let complete = chars.len() - dots.len() == CODE_LENGTH;
    complete && !dots.is_empty() && dots != PRINTED_DOTS
}

/// Trim, drop the dots and spaces, then check that eight ASCII digits remain (`ncm.R1`).
fn canonical(function: &'static str, value: &str) -> Result<String, Error> {
    norm::canonical(function, value, &SHAPE)
}

/// Whether `value` is one of the 10,516 items of the table, after the shape and dot checks (`ncm.R2`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    if dot_out_of_place(value) {
        return false;
    }
    canonical("ncm.isValid", value).is_ok_and(|digits| {
        let item = mask(MASK, &digits);
        items().contains(item.as_str())
    })
}

/// The items of the table as a set, built once on first use.
fn items() -> &'static HashSet<&'static str> {
    static ITEMS: OnceLock<HashSet<&'static str>> = OnceLock::new();
    ITEMS.get_or_init(|| NCM_NCM.iter().copied().collect())
}

/// Masks the item as `NNNN.NN.NN` (`ncm.R3`). Checks the shape only, not the table.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value breaks `ncm.R1`.
pub fn format(value: &str) -> Result<String, Error> {
    Ok(mask(MASK, &checked("ncm.format", value)?))
}

/// The eight digits, or `invalid_input` with `ncm.R3` for a dot out of place, else `ncm.R1`.
fn checked(function: &'static str, value: &str) -> Result<String, Error> {
    if dot_out_of_place(value) {
        return Err(invalid_input(function, "ncm.R3"));
    }
    canonical(function, value)
}

/// The 8-digit canonical form (`ncm.R3`). Checks the shape only, not the table.
///
/// # Errors
///
/// As [`format()`].
pub fn parse(value: &str) -> Result<String, Error> {
    checked("ncm.parse", value)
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
            "0101 .21.00",
            " 9706.90.00 ",
        ] {
            assert!(is_valid(v), "{v}");
        }
        for v in ["01.01.21.00", "0101.2100"] {
            assert!(!is_valid(v), "{v}");
            assert_eq!(format(v).unwrap_err().rule, "ncm.R3", "{v}");
            assert_eq!(parse(v).unwrap_err().rule, "ncm.R3", "{v}");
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
