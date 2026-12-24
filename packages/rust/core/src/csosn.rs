//! CSOSN, the operation code of Simples Nacional: 3 digits (`csosn.R1`-`csosn.R5`).
//!
//! ```
//! use brasil_interface::csosn;
//! assert!(csosn::is_valid("102"));
//! assert!(!csosn::is_valid("104"));
//! ```

use crate::norm::bounded;

/// The 10 codes of Annex III-A (`csosn.R3`).
const CODES: [&str; 10] = [
    "101", "102", "103", "201", "202", "203", "300", "400", "500", "900",
];

/// Whether the value is one of the 10 CSOSN codes of Annex III-A (`csosn.R5`). Only the ends are
/// trimmed, and its spaces are removed (`csosn.R2`, C-NORM-3). The CRT is not checked (`csosn.R4`, a use rule).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    bounded(value).is_some_and(|s| CODES.contains(&s.replace(' ', "").as_str()))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn checks_the_ten_codes() {
        for v in ["101", "203", "300", "900", " 500 ", "\u{3000}400\u{3000}"] {
            assert!(is_valid(v), "{v}");
        }
        for v in ["104", "100", "1010", "10", "", "10a", "９00", "1.02", "0"] {
            assert!(!is_valid(v), "{v}");
        }
        assert!(!is_valid(&"1".repeat(257)));
    }
}
