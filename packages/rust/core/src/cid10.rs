//! CID-10, a code of the disease list: a letter, two digits and an optional subdivision digit
//! (`cid10.R1`-`cid10.R6`).
//!
//! ```
//! use brasil_interface::cid10;
//! assert!(cid10::is_valid("A00.0"));
//! assert_eq!(cid10::format("a000").unwrap(), "A00.0");
//! ```

use crate::Error;
use crate::error::invalid_input;
use crate::generated_cid10_cid10::CID10_CID10;
use crate::norm::bounded;

const SEPARATORS: [char; 2] = ['.', ' '];

/// One CID-10 code, as [`get`] returns it. A flag is `None` when the source leaves it empty.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Cid10Info {
    /// The canonical code, 3 or 4 characters, e.g. `A000`.
    pub code: &'static str,
    /// The description, in Portuguese.
    pub description: &'static str,
    /// The `CLASSIF` flag of the source.
    pub classif: Option<&'static str>,
    /// The `RESTRSEXO` flag of the source.
    pub restr_sexo: Option<&'static str>,
    /// The `CAUSAOBITO` flag of the source.
    pub causa_obito: Option<&'static str>,
}

/// Trim, drop the separators, fold a-z, then check the characters (`cid10.R2` for a symbol) and the
/// shape (`cid10.R1`).
fn canonical(function: &'static str, value: &str) -> Result<String, Error> {
    let s: String = bounded(value)
        .ok_or_else(|| invalid_input(function, "cid10.R1"))?
        .chars()
        .filter(|c| !SEPARATORS.contains(c))
        .map(|c| c.to_ascii_uppercase())
        .collect();
    if s.chars().any(|c| !c.is_alphanumeric()) {
        return Err(invalid_input(function, "cid10.R2"));
    }
    let shape_ok = (3..=4).contains(&s.len())
        && s.chars().enumerate().all(|(i, c)| {
            if i == 0 {
                c.is_ascii_uppercase()
            } else {
                c.is_ascii_digit()
            }
        });
    if shape_ok {
        Ok(s)
    } else {
        Err(invalid_input(function, "cid10.R1"))
    }
}

/// Whether `value` is a code of the CID-10 list (`cid10.R1`-`cid10.R3`). Never fails.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    canonical("cid10.isValid", value)
        .is_ok_and(|s| CID10_CID10.iter().any(|row| row.0 == s.as_str()))
}

/// `AAA.D` for 4 characters and `AAA` for 3. No check of the list.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is malformed.
pub fn format(value: &str) -> Result<String, Error> {
    let s = canonical("cid10.format", value)?;
    let dotted = match s.split_at_checked(3) {
        Some((head, tail)) if !tail.is_empty() => Some(format!("{head}.{tail}")),
        _ => None,
    };
    Ok(dotted.unwrap_or(s))
}

/// The canonical form, `AAA` or `AAAD`, with no dot. No check of the list.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is malformed.
pub fn parse(value: &str) -> Result<String, Error> {
    canonical("cid10.parse", value)
}

/// The record of a code in the list, or `None` if the code is absent or malformed (C-NULL-1).
#[must_use]
pub fn get(value: &str) -> Option<Cid10Info> {
    let s = canonical("cid10.get", value).ok()?;
    CID10_CID10.iter().find(|row| row.0 == s.as_str()).map(
        |&(code, description, classif, restr_sexo, causa_obito)| Cid10Info {
            code,
            description,
            classif,
            restr_sexo,
            causa_obito,
        },
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn format_dots_a_subcategory_and_leaves_a_category() {
        assert_eq!(format("a000").unwrap(), "A00.0");
        assert_eq!(format("A09").unwrap(), "A09");
    }

    #[test]
    fn a_symbol_is_r2_and_any_other_bad_shape_is_r1() {
        assert_eq!(parse("A!00").unwrap_err().rule, "cid10.R2");
        assert_eq!(parse("A0O0").unwrap_err().rule, "cid10.R1");
        assert_eq!(parse("A0000").unwrap_err().rule, "cid10.R1");
        assert_eq!(parse("").unwrap_err().rule, "cid10.R1");
        assert_eq!(parse(&"A".repeat(257)).unwrap_err().rule, "cid10.R1");
    }

    #[test]
    fn get_returns_the_record_or_none() {
        assert_eq!(get("A00").map(|r| r.code), None);
        assert_eq!(get("1A00"), None);
        assert_eq!(get("D630").map(|r| r.classif), Some(Some("*")));
    }
}
