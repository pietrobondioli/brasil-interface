//! NBS, the national services code: nine digits, the first of them 1, shown `N.NNNN.NN.NN`
//! (`nbs.R1`-`nbs.R4`).
//!
//! ```
//! use brasil_interface::nbs;
//! assert!(nbs::is_valid("1.0101.11.00"));
//! assert_eq!(nbs::format("101011100").unwrap(), "1.0101.11.00");
//! assert_eq!(nbs::get("101011100").unwrap().code, "101011100");
//! ```

use crate::Error;
use crate::error::invalid_input;
use crate::generated_nbs_codes::NBS_CODES;
use crate::norm::{self, Shape, mask};

const SHAPE: Shape = Shape {
    separators: &['.', ' '],
    alnum: false,
    lengths: &[9],
    rule: "nbs.R1",
    steps: None,
};
const MASK: &str = "d.dddd.dd.dd";
const RULE: &str = "nbs.R1";

/// Result of [`get`] (`nbs.R3`).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct NbsInfo {
    /// The nine-digit code.
    pub code: String,
    /// The title printed on the code's row.
    pub title: String,
}

/// Drop the dots and spaces, then check nine digits with the first of them 1 (`nbs.R1`). Every
/// shape error names `nbs.R1`.
fn canonical(function: &'static str, value: &str) -> Result<String, Error> {
    let digits = norm::canonical(function, value, &SHAPE)?;
    if digits.starts_with('1') {
        Ok(digits)
    } else {
        Err(invalid_input(function, RULE))
    }
}

/// Whether `value` is one of the 915 codes of the table (`nbs.R2`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    get(value).is_some()
}

/// The record of a code (`nbs.R3`), or `None` when the value is not one of the 915 codes of the
/// table, malformed values included (`C-NULL-1`). Never fails.
#[must_use]
pub fn get(value: &str) -> Option<NbsInfo> {
    let digits = canonical("nbs.get", value).ok()?;
    NBS_CODES
        .iter()
        .find(|row| row.0 == digits)
        .map(|&(code, title)| NbsInfo {
            code: code.to_owned(),
            title: title.to_owned(),
        })
}

/// Masks the code as `N.NNNN.NN.NN` (`nbs.R4`). Checks the shape only, not the table.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value breaks `nbs.R1`.
pub fn format(value: &str) -> Result<String, Error> {
    Ok(mask(MASK, &canonical("nbs.format", value)?))
}

/// The nine-digit canonical form (`nbs.R4`). Checks the shape only, not the table.
///
/// # Errors
///
/// As [`format()`].
pub fn parse(value: &str) -> Result<String, Error> {
    canonical("nbs.parse", value)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn checks_the_table() {
        for v in [
            "1.0101.11.00",
            "101011100",
            " 1 0101.11.00\n",
            "1.0101..11.00",
        ] {
            assert!(is_valid(v), "{v}");
        }
        for v in [
            "1.0101.2",
            "1.0101.99.00",
            "1.0402.11.10",
            "1.0402.11.11",
            "2.0101.11.00",
            "1.0101.11",
            "1-0101-11-00",
            "１.0101.11.00",
            "",
        ] {
            assert!(!is_valid(v), "{v}");
        }
        assert!(!is_valid(&"1".repeat(257)));
    }

    #[test]
    fn gets_the_record() {
        let info = get("1.0101.11.00").unwrap();
        assert_eq!(info.code, "101011100");
        assert_eq!(
            info.title,
            "Serviços de construção de edificações residenciais de um e dois pavimentos"
        );
        assert!(
            get("1.2003.24.00")
                .unwrap()
                .title
                .starts_with("Serviços de instalação")
        );
        assert!(get("1.0101.2").is_none());
        assert!(get("1.0402.11.90").is_none());
        assert!(get("2.0101.11.00").is_none());
        assert!(get("").is_none());
    }

    #[test]
    fn formats_and_parses_the_shape() {
        assert_eq!(format("101011100").unwrap(), "1.0101.11.00");
        assert_eq!(format(" 1.0101.11.00 ").unwrap(), "1.0101.11.00");
        assert_eq!(format("1.0402.11.10").unwrap(), "1.0402.11.10");
        assert_eq!(parse("1.0101.11.00").unwrap(), "101011100");
        assert_eq!(parse("1.0402.11.10").unwrap(), "104021110");
    }

    #[test]
    fn names_nbs_r1_for_a_wrong_shape() {
        for v in ["1.0101.11", "2.0101.11.00", "", "1-0101-11-00"] {
            assert_eq!(parse(v).unwrap_err().rule, "nbs.R1", "{v}");
            assert_eq!(format(v).unwrap_err().kind.as_str(), "invalid_input");
        }
        assert_eq!(parse(&"1".repeat(300)).unwrap_err().rule, "nbs.R1");
    }
}
