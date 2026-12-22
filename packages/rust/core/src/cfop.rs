//! CFOP, the fiscal code of an operation or service: 4 digits, shown as `X.XXX` (`cfop.R1`-`cfop.R7`).
//!
//! ```
//! use brasil_interface::cfop;
//! assert!(cfop::is_valid("5.102"));
//! assert_eq!(cfop::format("5102").unwrap(), "5.102");
//! assert_eq!(cfop::get("5102").unwrap().direction, "outbound");
//! ```

use crate::Error;
use crate::error::invalid_input;
use crate::generated_cfop_cfop::CFOP_CFOP;
use crate::norm::{self, bounded, mask};

const SEPARATORS: [char; 2] = ['.', ' '];
const MASK: &str = "d.ddd";

/// Result of [`get`] (`cfop.R4`, `cfop.R5`).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CfopInfo {
    /// The code in the `X.XXX` form.
    pub code: String,
    /// The wording in force (`cfop.R5`).
    pub description: String,
    /// `inbound` (first digit 1, 2 or 3) or `outbound` (5, 6 or 7).
    pub direction: String,
    /// `state`, `otherStates` or `abroad`, from the first digit (`cfop.R4`).
    pub destination: String,
}

/// Trim, drop the dots and spaces, then check the characters: a symbol gives `cfop.R2`, a letter or
/// another digit gives `cfop.R1`. Then the length (`cfop.R1`). Each error names the rule that failed.
fn canonical(function: &'static str, value: &str) -> Result<String, Error> {
    let trimmed = bounded(value).ok_or_else(|| invalid_input(function, "cfop.R1"))?;
    let bare: String = trimmed
        .chars()
        .filter(|c| !SEPARATORS.contains(c))
        .collect();
    if bare.chars().any(|c| !c.is_alphanumeric()) {
        return Err(invalid_input(function, "cfop.R2"));
    }
    norm::canonical(function, &bare, &[], false, &[4], "cfop.R1")
}

/// Whether `value` is one of the 619 codes of the table, after the shape checks (`cfop.R3`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    get(value).is_some()
}

/// The record of a code (`cfop.R4`, `cfop.R5`), or `None` when the value is not one of the 619
/// codes of the table, malformed values included (`C-NULL-1`). Never fails.
#[must_use]
pub fn get(value: &str) -> Option<CfopInfo> {
    let digits = canonical("cfop.get", value).ok()?;
    CFOP_CFOP
        .iter()
        .find(|row| row.0.replace('.', "") == digits)
        .map(|&(code, description, direction, destination)| CfopInfo {
            code: code.to_owned(),
            description: description.to_owned(),
            direction: direction.to_owned(),
            destination: destination.to_owned(),
        })
}

/// Masks the code as `X.XXX` (`cfop.R6`). Checks the shape only, not the table.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value breaks `cfop.R1` or
/// `cfop.R2`.
pub fn format(value: &str) -> Result<String, Error> {
    Ok(mask(MASK, &canonical("cfop.format", value)?))
}

/// The 4-digit canonical form (`cfop.R7`). Checks the shape only, not the table.
///
/// # Errors
///
/// As [`format()`].
pub fn parse(value: &str) -> Result<String, Error> {
    canonical("cfop.parse", value)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn checks_the_table() {
        for v in ["5.102", "5102", " 5 102 ", "5.1.02", "1.101", "7.102"] {
            assert!(is_valid(v), "{v}");
        }
        for v in [
            "1.000",
            "0000",
            "5.10",
            "5.1022",
            "",
            "5-102",
            "５102",
            "5a02",
            "5\u{3000}102",
        ] {
            assert!(!is_valid(v), "{v}");
        }
        assert!(!is_valid(&"5".repeat(257)));
    }

    #[test]
    fn gets_the_record() {
        let info = get("5102").unwrap();
        assert_eq!(info.code, "5.102");
        assert_eq!(info.direction, "outbound");
        assert_eq!(info.destination, "state");
        assert!(info.description.starts_with("Venda de mercadoria"));
        assert_eq!(get("6.102").unwrap().destination, "otherStates");
        assert_eq!(get(" 7 102 ").unwrap().destination, "abroad");
        assert_eq!(get("1.101").unwrap().direction, "inbound");
        assert!(get("1.000").is_none());
        assert!(get("a102").is_none());
        assert!(get(&"5".repeat(257)).is_none());
    }

    #[test]
    fn formats_and_parses_the_shape() {
        assert_eq!(format("5102").unwrap(), "5.102");
        assert_eq!(format("5.102").unwrap(), "5.102");
        assert_eq!(format("1000").unwrap(), "1.000");
        assert_eq!(parse("5 102").unwrap(), "5102");
        assert_eq!(parse("\u{a0}5.102\u{a0}").unwrap(), "5102");
    }

    #[test]
    fn names_the_rule_a_bad_value_breaks() {
        for (v, rule) in [
            ("5-102", "cfop.R2"),
            ("5/102", "cfop.R2"),
            ("5\u{a0}1\u{a0}02", "cfop.R2"),
            ("5a02", "cfop.R1"),
            ("５102", "cfop.R1"),
            ("510", "cfop.R1"),
            ("51022", "cfop.R1"),
            ("", "cfop.R1"),
            ("5\u{3000}102", "cfop.R2"),
        ] {
            assert_eq!(parse(v).unwrap_err().rule, rule, "{v}");
            assert_eq!(format(v).unwrap_err().kind.as_str(), "invalid_input");
        }
        assert_eq!(parse(&"5".repeat(257)).unwrap_err().rule, "cfop.R1");
    }
}
