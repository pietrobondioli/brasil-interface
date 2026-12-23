//! CEST, the fiscal code of goods under substitution: 7 digits, shown as `SS.III.SS` (`cest.R1`-`cest.R3`).
//!
//! `get` and `is_valid` read the item table of the Convênio ICMS 142/2018, in force on 22/12/2026.
//!
//! ```
//! use brasil_interface::cest;
//! assert_eq!(cest::format("1000100").unwrap(), "10.001.00");
//! assert!(cest::is_valid("03.010.00"));
//! ```

use std::collections::HashMap;
use std::sync::OnceLock;

use crate::Error;
use crate::error::invalid_input;
use crate::generated_cest_cest::CEST_CEST;
use crate::generated_cest_segments::CEST_SEGMENTS;
use crate::norm::{self, bounded, mask};

const SEPARATORS: [char; 2] = ['.', ' '];
const MASK: &str = "dd.ddd.dd";

/// One item in force of a CEST code (`cest.R6`).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CestItem {
    /// The annex, in Roman numerals.
    pub annex: String,
    /// The item as printed in the annex.
    pub item: String,
    /// The NCM entries as printed, in order (`cest.R9`). Empty when the item has none.
    pub ncm: Vec<String>,
    /// The description as printed.
    pub description: String,
}

/// Result of [`get`] (`cest.R4`, `cest.R5`, `cest.R6`).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CestInfo {
    /// The 7-digit canonical code.
    pub cest: String,
    /// The name of the segment (Annex I, `cest.R4`).
    pub segment: String,
    /// The items in force of the code, in annex order (`cest.R5`).
    pub items: Vec<CestItem>,
}

/// Whether `value` is an item in force of the table, after the shape checks (`cest.R1` to `cest.R5`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    get(value).is_some()
}

/// The record of a code (`cest.R4`, `cest.R5`, `cest.R6`), or `None` when the value is not an item
/// in force, malformed values included (`C-NULL-1`). Never fails.
#[must_use]
pub fn get(value: &str) -> Option<CestInfo> {
    let digits = canonical("cest.get", value).ok()?;
    let segment = CEST_SEGMENTS
        .iter()
        .find(|(code, _)| *code == &digits[..2])?
        .1;
    let items = items_by_code().get(&digits)?.clone();
    Some(CestInfo {
        cest: digits,
        segment: segment.to_owned(),
        items,
    })
}

/// The items of each code, built once from [`CEST_CEST`] in table order (annex, then item).
fn items_by_code() -> &'static HashMap<String, Vec<CestItem>> {
    static INDEX: OnceLock<HashMap<String, Vec<CestItem>>> = OnceLock::new();
    INDEX.get_or_init(|| {
        let mut index: HashMap<String, Vec<CestItem>> = HashMap::new();
        for &(cest, annex, item, ncm, description) in CEST_CEST {
            index
                .entry(cest.replace('.', ""))
                .or_default()
                .push(CestItem {
                    annex: annex.to_owned(),
                    item: item.to_owned(),
                    ncm: ncm.iter().map(|&n| n.to_owned()).collect(),
                    description: description.to_owned(),
                });
        }
        index
    })
}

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

    #[test]
    fn gets_the_items_in_force() {
        let info = get("03.010.00").unwrap();
        assert_eq!(info.cest, "0301000");
        assert_eq!(
            info.segment,
            "Cervejas, chopes, refrigerantes, águas e outras bebidas"
        );
        assert_eq!(info.items.len(), 3);
        assert_eq!(info.items[0].ncm, ["2202.10.00", "2202.99.00"]);
        assert_eq!(get("03.003.00").unwrap().items[0].annex, "IV");
        assert_eq!(get("01.999.00").unwrap().items[0].ncm, Vec::<String>::new());
        assert!(get("01.110.00").is_none());
        assert!(!is_valid("99.999.99"));
        assert!(get("1").is_none());
    }
}
