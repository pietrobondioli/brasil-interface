//! CST IBS/CBS, the tax situation code of an IBS or CBS operation: 3 digits (`cstIbsCbs.R1`-`cstIbsCbs.R3`).
//!
//! ```
//! use brasil_interface::cst_ibs_cbs;
//! assert!(cst_ibs_cbs::is_valid(" 4 10 "));
//! assert_eq!(cst_ibs_cbs::get("410").unwrap().description, "Imunidade e não incidência");
//! ```

use crate::generated_cst_ibs_cbs_cst_ibs_cbs::CST_IBS_CBS_CST_IBS_CBS;
use crate::norm::{self, Shape};

const SHAPE: Shape = Shape {
    separators: &[' '],
    alnum: false,
    lengths: &[3],
    rule: "cstIbsCbs.R1",
    steps: None,
};

/// Result of [`get`] (`cstIbsCbs.R2`, `cstIbsCbs.R3`).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CstIbsCbsInfo {
    /// The three-digit code.
    pub code: String,
    /// The description as printed on the SVRS page.
    pub description: String,
    /// The first day the code is in force, as the page gives it (`YYYY-MM-DD`).
    pub valid_from: String,
    /// The last day the code is in force, or `None` while it is in force (DEC-245).
    pub valid_until: Option<String>,
}

/// Trim, drop the spaces, then check that three ASCII digits remain (`cstIbsCbs.R1`).
fn canonical(value: &str) -> Option<String> {
    norm::canonical("cstIbsCbs.get", value, &SHAPE).ok()
}

/// Whether `value` is one of the 18 codes of the table, after the shape check (`cstIbsCbs.R2`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    get(value).is_some()
}

/// The record of a code (`cstIbsCbs.R2`, `cstIbsCbs.R3`), or `None` when the value is not one of
/// the 18 codes, malformed values included (`C-NULL-1`). Never fails.
#[must_use]
pub fn get(value: &str) -> Option<CstIbsCbsInfo> {
    let code = canonical(value)?;
    CST_IBS_CBS_CST_IBS_CBS
        .iter()
        .find(|row| row.0 == code)
        .map(
            |&(code, description, valid_from, valid_until)| CstIbsCbsInfo {
                code: code.to_owned(),
                description: description.to_owned(),
                valid_from: valid_from.to_owned(),
                valid_until: valid_until.map(str::to_owned),
            },
        )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn checks_the_table() {
        for v in ["830", " 410 ", "4 10"] {
            assert!(is_valid(v), "{v}");
        }
        for v in ["001", "00", "0000", "41O", "", "４１０"] {
            assert!(!is_valid(v), "{v}");
        }
        assert!(!is_valid(&"4".repeat(257)));
    }

    #[test]
    fn gets_the_record() {
        let info = get("410").unwrap();
        assert_eq!(info.code, "410");
        assert_eq!(info.description, "Imunidade e não incidência");
        assert_eq!(info.valid_from, "2025-05-01");
        assert_eq!(info.valid_until, None);
        assert_eq!(get("550").unwrap().description, "Suspensão");
        assert!(get("001").is_none());
        assert!(get("41O").is_none());
        assert!(get(&"4".repeat(257)).is_none());
    }
}
