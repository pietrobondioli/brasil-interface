//! CEST, the fiscal code of goods under substitution: 7 digits, shown as `SS.III.SS` (`cest.R1`-`cest.R3`).
//!
//! The item table is not built yet, so this module has no `is_valid` or `get`. It checks the shape
//! only.
//!
//! ```
//! use brasil_interface::cest;
//! assert_eq!(cest::format("1000100").unwrap(), "10.001.00");
//! ```

use crate::Error;
use crate::error::invalid_input;
use crate::norm::{self, bounded, mask};

const SEPARATORS: [char; 2] = ['.', ' '];
const MASK: &str = "dd.ddd.dd";

/// Trim, drop the dots and spaces, then check the characters: a symbol gives `cest.R3`, a letter or
/// another digit gives `cest.R1`. Then the length (`cest.R1`). Each error names the rule that failed.
fn canonical(function: &'static str, value: &str) -> Result<String, Error> {
    let trimmed = bounded(value).ok_or_else(|| invalid_input(function, "cest.R1"))?;
    let bare: String = trimmed
        .chars()
        .filter(|c| !SEPARATORS.contains(c))
        .collect();
    if bare.chars().any(|c| !c.is_alphanumeric()) {
        return Err(invalid_input(function, "cest.R3"));
    }
    norm::canonical(function, &bare, &[], false, &[7], "cest.R1")
}

/// Masks the 7 digits as `SS.III.SS` (`cest.R7`). Checks the shape only, not the segments or the
/// items in force.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value breaks `cest.R1` or
/// `cest.R3`.
pub fn format(value: &str) -> Result<String, Error> {
    Ok(mask(MASK, &canonical("cest.format", value)?))
}

/// The 7-digit canonical form (`cest.R8`). Checks the shape only, not the segments or the items in
/// force.
///
/// # Errors
///
/// As [`format()`].
pub fn parse(value: &str) -> Result<String, Error> {
    canonical("cest.parse", value)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn formats_and_parses_the_shape() {
        assert_eq!(format("1000100").unwrap(), "10.001.00");
        assert_eq!(format("10.001.00").unwrap(), "10.001.00");
        assert_eq!(format(" 1000100 ").unwrap(), "10.001.00");
        assert_eq!(parse("10 001 00").unwrap(), "1000100");
        assert_eq!(parse("\u{a0}1000100\u{a0}").unwrap(), "1000100");
    }

    #[test]
    fn names_the_rule_a_bad_value_breaks() {
        for (v, rule) in [
            ("10-001-00", "cest.R3"),
            ("10\u{3000}001", "cest.R3"),
            ("10a001 00", "cest.R1"),
            ("１000100", "cest.R1"),
            ("100010", "cest.R1"),
            ("10000100", "cest.R1"),
            ("", "cest.R1"),
        ] {
            assert_eq!(parse(v).unwrap_err().rule, rule, "{v}");
            assert_eq!(format(v).unwrap_err().kind.as_str(), "invalid_input");
        }
        assert_eq!(parse(&"1".repeat(257)).unwrap_err().rule, "cest.R1");
    }
}
