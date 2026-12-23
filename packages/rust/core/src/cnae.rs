//! CNAE, the economic activity code: 1,332 subclass codes of seven digits, shown as `NNNN-N/NN`
//! (`cnae.R1`-`cnae.R6`).
//!
//! ```
//! use brasil_interface::cnae;
//! assert!(cnae::is_valid("4929-9/02"));
//! assert_eq!(cnae::format("4929902").unwrap(), "4929-9/02");
//! assert_eq!(cnae::get("4929902").unwrap().code, "4929902");
//! ```

use crate::Error;
use crate::error::invalid_input;
use crate::generated_cnae_cnae::CNAE_CNAE;
use crate::norm::{bounded, mask};

const MASK: &str = "dddd-d/dd";
/// The ASCII symbols that are not the hyphen and the slash (`cnae.R6`, step 1).
const SYMBOLS: &str = "!\"#$%&'()*+,.:;<=>?@[\\]^_`{|}~";

/// Result of [`get`] (`cnae.R4`).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CnaeInfo {
    /// The seven-digit code.
    pub code: String,
    /// The description as the source serves it (`cnae.R4`).
    pub description: String,
}

/// The seven digits of `value` when it satisfies `cnae.R1` and `cnae.R3`: spaces dropped anywhere,
/// then seven digits or the printed `NNNN-N/NN` form.
fn digits(value: &str) -> Option<String> {
    let chars: Vec<char> = bounded(value)?.chars().filter(|&c| c != ' ').collect();
    let digits: String = match chars.as_slice() {
        [_, _, _, _, _, _, _] => chars.iter().collect(),
        [d1, d2, d3, d4, '-', d5, '/', d6, d7] => {
            [d1, d2, d3, d4, d5, d6, d7].into_iter().collect()
        }
        _ => return None,
    };
    digits.chars().all(|c| c.is_ascii_digit()).then_some(digits)
}

/// The rule a bad value breaks, in the order of `cnae.R6` (DEC-211): a symbol, then a non-digit,
/// then the printed form, then the count.
fn rule(value: &str) -> &'static str {
    let Some(trimmed) = bounded(value) else {
        return "cnae.R1";
    };
    let s: String = trimmed.chars().filter(|&c| c != ' ').collect();
    if s.chars().any(|c| SYMBOLS.contains(c)) {
        "cnae.R3"
    } else if s
        .chars()
        .any(|c| !(c.is_ascii_digit() || c == '-' || c == '/'))
    {
        "cnae.R1"
    } else if s.contains(['-', '/']) {
        "cnae.R3"
    } else {
        "cnae.R1"
    }
}

/// Whether `value` is one of the 1,332 subclass codes of the table (`cnae.R2`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    get(value).is_some()
}

/// The record of a code (`cnae.R2`, `cnae.R4`), or `None` when the value is not one of the 1,332
/// codes, malformed values included (`C-NULL-1`). Never fails.
#[must_use]
pub fn get(value: &str) -> Option<CnaeInfo> {
    let code = digits(value)?;
    CNAE_CNAE
        .iter()
        .find(|row| row.0 == code)
        .map(|&(code, description)| CnaeInfo {
            code: code.to_owned(),
            description: description.to_owned(),
        })
}

/// Masks the code as `NNNN-N/NN` (`cnae.R5`). Checks the shape only, not the table.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value breaks `cnae.R1` or
/// `cnae.R3`.
pub fn format(value: &str) -> Result<String, Error> {
    let code = digits(value).ok_or_else(|| invalid_input("cnae.format", rule(value)))?;
    Ok(mask(MASK, &code))
}

/// The seven-digit canonical form (`cnae.R3`). Checks the shape only, not the table.
///
/// # Errors
///
/// As [`format()`].
pub fn parse(value: &str) -> Result<String, Error> {
    digits(value).ok_or_else(|| invalid_input("cnae.parse", rule(value)))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn cap_ok() -> String {
        format!("4929902{}", " ".repeat(249))
    }

    #[test]
    fn checks_the_table() {
        for v in [
            "4929902",
            "4929-9/02",
            " 4929902 ",
            "49 29902",
            "4929 -9/ 02",
            "9700500",
        ] {
            assert!(is_valid(v), "{v}");
        }
        assert!(is_valid(&cap_ok()));
        for v in [
            "0111300",
            "0000000",
            "",
            "   ",
            "492990",
            "49299022",
            "49.29902",
            "4929-9-02",
            "4929x02",
            "４９２９９０２",
            "4929\n902",
        ] {
            assert!(!is_valid(v), "{v}");
        }
        assert!(!is_valid(&format!("{}{}", cap_ok(), " ")));
    }

    #[test]
    fn gets_the_record() {
        let info = get("4929-9/02").unwrap();
        assert_eq!(info.code, "4929902");
        assert!(
            info.description
                .starts_with("TRANSPORTE RODOVIÁRIO COLETIVO")
        );
        assert_eq!(
            get("5611205").unwrap().description.chars().last(),
            Some(' ')
        );
        assert!(get("0111300").is_none());
        assert!(get("4929.9x2").is_none());
    }

    #[test]
    fn formats_and_parses_the_shape() {
        assert_eq!(format("4929902").unwrap(), "4929-9/02");
        assert_eq!(format("4929-9/02").unwrap(), "4929-9/02");
        assert_eq!(format("0000000").unwrap(), "0000-0/00");
        assert_eq!(parse("4929-9/02").unwrap(), "4929902");
        assert_eq!(parse("\u{a0}4929 902\u{a0}").unwrap(), "4929902");
        assert_eq!(parse(&cap_ok()).unwrap(), "4929902");
    }

    #[test]
    fn names_the_rule_a_bad_value_breaks() {
        for (v, rule) in [
            ("49.29902", "cnae.R3"),
            ("49.29-9-02", "cnae.R3"),
            ("4929-9-02", "cnae.R3"),
            ("4929-9/0", "cnae.R3"),
            ("4929x02", "cnae.R1"),
            ("4929É02", "cnae.R1"),
            ("４９２９９０２", "cnae.R1"),
            ("4929\n902", "cnae.R1"),
            ("492990", "cnae.R1"),
            ("", "cnae.R1"),
        ] {
            assert_eq!(parse(v).unwrap_err().rule, rule, "{v}");
            assert_eq!(format(v).unwrap_err().kind.as_str(), "invalid_input");
        }
        assert_eq!(
            parse(&format!("{}{}", cap_ok(), " ")).unwrap_err().rule,
            "cnae.R1"
        );
    }
}
