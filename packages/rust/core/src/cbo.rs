//! CBO 2002, an occupation code of the MTE list: six digits, or `NNNN-NN` (`cbo.R1`-`cbo.R3`).
//!
//! ```
//! use brasil_interface::cbo;
//! assert!(cbo::is_valid("6125-10"));
//! assert_eq!(cbo::format("612510").unwrap(), "6125-10");
//! ```

use crate::Error;
use crate::error::invalid_input;
use crate::generated_cbo_cbo::CBO_CBO;
use crate::norm::{all_digits, bounded};

/// The printed form `NNNN-NN` has its hyphen here (`cbo.R2`, DEC-122).
const HYPHEN_AT: usize = 4;

/// One occupation of the list, as [`get`] returns it. `title` is as the MTE prints it.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct CboInfo {
    /// The six digits, e.g. `612510`.
    pub code: &'static str,
    /// The title, in Portuguese.
    pub title: &'static str,
}

/// The six digits of `value`, or the rule it breaks. The cap and the type give `cbo.R1` first. A symbol
/// is `cbo.R2`: the hyphen counts only at index 4. A letter, a digit outside ASCII or a wrong length is
/// `cbo.R1`. The ASCII space is a separator anywhere.
fn digits(function: &'static str, value: &str) -> Result<String, Error> {
    let trimmed = bounded(value).ok_or_else(|| invalid_input(function, "cbo.R1"))?;
    let chars: Vec<char> = trimmed.chars().filter(|&c| c != ' ').collect();
    let symbol = chars.iter().enumerate().any(|(i, &c)| {
        if c == '-' {
            i != HYPHEN_AT
        } else {
            !c.is_ascii_alphanumeric()
        }
    });
    if symbol {
        return Err(invalid_input(function, "cbo.R2"));
    }
    let bare: String = chars.into_iter().filter(|&c| c != '-').collect();
    if bare.len() == 6 && all_digits(&bare) {
        Ok(bare)
    } else {
        Err(invalid_input(function, "cbo.R1"))
    }
}

/// Whether `value` is one of the 2,694 codes of the CBO 2002 list (`cbo.R1`-`cbo.R3`). Never fails.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    get(value).is_some()
}

/// `NNNN-NN`, the printed form. No check of the list.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is malformed.
pub fn format(value: &str) -> Result<String, Error> {
    let s = digits("cbo.format", value)?;
    Ok(format!("{}-{}", &s[..HYPHEN_AT], &s[HYPHEN_AT..]))
}

/// The six digits, with no hyphen. No check of the list.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is malformed.
pub fn parse(value: &str) -> Result<String, Error> {
    digits("cbo.parse", value)
}

/// The record of a code in the list, or `None` if the code is absent or malformed (C-NULL-1).
#[must_use]
pub fn get(value: &str) -> Option<CboInfo> {
    let code = digits("cbo.get", value).ok()?;
    CBO_CBO
        .iter()
        .find(|row| row.0 == code.as_str())
        .map(|&(code, title)| CboInfo { code, title })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn accepts_six_digits_and_the_hyphenated_form_with_spaces_anywhere() {
        assert!(is_valid("612510"));
        assert!(is_valid("6125-10"));
        assert!(is_valid(" 6 1 2 5 1 0 "));
        assert!(is_valid("6125 - 10"));
    }

    #[test]
    fn format_adds_the_hyphen_and_parse_gives_the_digits() {
        assert_eq!(format("612510").unwrap(), "6125-10");
        assert_eq!(format(" 6125-10 ").unwrap(), "6125-10");
        assert_eq!(parse(" 6125-10 ").unwrap(), "612510");
    }

    #[test]
    fn a_symbol_is_r2() {
        for v in [
            "6125.10",
            "612-510",
            "6125-1-0",
            "-612510",
            "6125_10",
            "6125\u{a7}10",
        ] {
            assert_eq!(parse(v).unwrap_err().rule, "cbo.R2", "{v}");
            assert!(!is_valid(v), "{v}");
        }
    }

    #[test]
    fn a_wrong_length_or_letter_is_r1_and_a_symbol_is_r2() {
        for v in ["\u{ff16}12510", "6125\u{e9}0"] {
            assert_eq!(parse(v).unwrap_err().rule, "cbo.R2", "{v}");
            assert_eq!(format(v).unwrap_err().rule, "cbo.R2", "{v}");
        }
        for v in ["", "61251", "6125100", "61251A", "6125-1"] {
            assert_eq!(parse(v).unwrap_err().rule, "cbo.R1", "{v}");
            assert_eq!(format(v).unwrap_err().rule, "cbo.R1", "{v}");
        }
    }

    #[test]
    fn the_cap_counts_before_the_trim() {
        assert!(is_valid(&format!("{}010105", " ".repeat(250))));
        assert_eq!(
            parse(&format!("{}010105", " ".repeat(251)))
                .unwrap_err()
                .rule,
            "cbo.R1"
        );
    }

    #[test]
    fn get_returns_the_record_or_none() {
        let info = get("6125-10").unwrap();
        assert_eq!(info.code, "612510");
        assert_ne!(info.title, "");
        assert_eq!(get("999999"), None);
        assert_eq!(get("61251"), None);
    }

    #[test]
    fn the_table_has_every_row_and_each_is_found() {
        assert_eq!(CBO_CBO.len(), 2694);
        for &(code, title) in CBO_CBO {
            assert_eq!(get(code), Some(CboInfo { code, title }));
            assert!(is_valid(code));
        }
    }
}
