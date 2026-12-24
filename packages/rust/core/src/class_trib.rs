//! cClassTrib, the tax classification code of a product: 6 digits (`classTrib.R1`-`classTrib.R3`).
//!
//! ```
//! use brasil_interface::class_trib;
//! assert!(class_trib::is_valid(" 410999 "));
//! assert_eq!(class_trib::get("41 0999").unwrap().cst, "410");
//! ```

use crate::generated_class_trib_class_trib::CLASS_TRIB_CLASS_TRIB;
use crate::norm::{self, Shape};

const SHAPE: Shape = Shape {
    separators: &[' '],
    alnum: false,
    lengths: &[6],
    rule: "classTrib.R1",
    steps: None,
};

/// Result of [`get`] (`classTrib.R2`, `classTrib.R3`).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ClassTribInfo {
    /// The six-digit code.
    pub code: String,
    /// The description as printed on the SVRS page.
    pub description: String,
    /// The CST code: the first three digits (`classTrib.R1`).
    pub cst: String,
    /// The first day the row is in force, as the page gives it (`YYYY-MM-DD`).
    pub valid_from: String,
    /// The last day the row is in force, or `None` while it is in force (DEC-245).
    pub valid_until: Option<String>,
}

/// Trim, drop the spaces, then check that six ASCII digits remain (`classTrib.R1`).
fn canonical(value: &str) -> Option<String> {
    norm::canonical("classTrib.get", value, &SHAPE).ok()
}

/// Whether `value` is one of the 173 codes of the table, after the shape check (`classTrib.R2`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    get(value).is_some()
}

/// The record of a code (`classTrib.R2`, `classTrib.R3`), or `None` when the value is not one of
/// the 173 codes, malformed values included (`C-NULL-1`). Never fails.
#[must_use]
pub fn get(value: &str) -> Option<ClassTribInfo> {
    let code = canonical(value)?;
    CLASS_TRIB_CLASS_TRIB.iter().find(|row| row.0 == code).map(
        |&(code, description, cst, valid_from, valid_until)| ClassTribInfo {
            code: code.to_owned(),
            description: description.to_owned(),
            cst: cst.to_owned(),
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
        for v in ["000001", " 410999 ", "41 0999", "000006"] {
            assert!(is_valid(v), "{v}");
        }
        for v in [
            "000007",
            "999999",
            "000-001",
            "000.001",
            "00001",
            "0000é1",
            "",
            "０００００１",
        ] {
            assert!(!is_valid(v), "{v}");
        }
        assert!(!is_valid(&"0".repeat(257)));
    }

    #[test]
    fn gets_the_record() {
        let info = get("550029").unwrap();
        assert_eq!(info.code, "550029");
        assert_eq!(info.description, "Zona de Processamento de Exportação");
        assert_eq!(info.cst, "550");
        assert_eq!(info.valid_from, "2026-01-01");
        assert_eq!(info.valid_until, None);
        assert_eq!(
            get("220001").unwrap().valid_until.as_deref(),
            Some("2026-01-01")
        );
        assert_eq!(get("41 0999").unwrap().code, "410999");
        assert_eq!(get("41 0999").unwrap().cst, "410");
        assert!(get("000007").is_none());
        assert!(get("000-001").is_none());
        assert!(get(&"0".repeat(257)).is_none());
    }
}
