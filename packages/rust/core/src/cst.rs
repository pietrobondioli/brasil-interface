//! ICMS CST, the tax situation code of a product: 3 digits `ABB`, an origin from Table A (0 to 8)
//! and a taxation from Table B (`cst.R1`-`cst.R5`).
//!
//! ```
//! use brasil_interface::cst;
//! assert!(cst::is_valid("000"));
//! assert!(!cst::is_valid("900"));
//! ```

use crate::norm::bounded;

/// The origins of Table A (`cst.R1`, `cst.R3`).
const ORIGINS: [&str; 9] = ["0", "1", "2", "3", "4", "5", "6", "7", "8"];
/// The taxations of Table B in force (`cst.R4`).
const TAXATIONS: [&str; 15] = [
    "00", "02", "10", "15", "20", "30", "40", "41", "50", "51", "53", "60", "61", "70", "90",
];

/// Whether the value is an ICMS CST in force: an origin from Table A followed by a Table B code
/// (`cst.R5`). Spaces are removed at any position (`cst.R2`, C-NORM-3).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    bounded(value).is_some_and(|s| {
        let s = s.replace(' ', "");
        s.get(..1).is_some_and(|o| ORIGINS.contains(&o))
            && s.get(1..).is_some_and(|t| TAXATIONS.contains(&t))
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn checks_origin_and_taxation() {
        for v in ["000", "100", "041", "853", " 060 ", "\u{a0}090\u{a0}"] {
            assert!(is_valid(v), "{v}");
        }
        for v in [
            "900", "003", "011", "0000", "00", "0", "", "a00", "０00", "0.00", "0ñ0", "é00",
        ] {
            assert!(!is_valid(v), "{v}");
        }
        assert!(!is_valid(&"0".repeat(257)));
    }
}
