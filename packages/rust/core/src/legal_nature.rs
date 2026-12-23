//! Legal nature (`natureza jurídica`): the 92 codes of the TNJ 2021, shown as `NNN-D` (`legalNature.R1`-`legalNature.R14`).
//!
//! ```
//! use brasil_interface::legal_nature;
//! assert!(legal_nature::is_valid("206-2"));
//! assert_eq!(legal_nature::format("2062").unwrap(), "206-2");
//! assert_eq!(legal_nature::get("2062").unwrap().description, "Sociedade Empresária Limitada");
//! ```

use crate::Error;
use crate::error::invalid_argument;
use crate::generated_data::LEGAL_NATURE_CATEGORIES;
use crate::generated_legal_nature_legal_nature::LEGAL_NATURE_LEGAL_NATURE;
use crate::norm::{self, mask, trim};
use crate::random;

const SEPARATORS: [char; 2] = ['-', ' '];
const MASK: &str = "ddd-d";
/// Every shape failure, a value over the cap included, is `legalNature.R8` (DEC-223, DEC-225).
const RULE: &str = "legalNature.R8";

/// Result of [`get`] and [`list`] (`legalNature.R9`, `legalNature.R10`).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct LegalNatureInfo {
    /// The 4-digit canonical code, e.g. `2062`.
    pub code: String,
    /// The name as the TNJ 2021 prints it.
    pub description: String,
    /// The first digit: `1` to `5` (`legalNature.R10`).
    pub category: String,
}

fn canonical(function: &'static str, value: &str) -> Result<String, Error> {
    norm::canonical(function, value, &SEPARATORS, false, &[4], RULE)
}

fn info(&(code, description, category): &(&str, &str, &str)) -> LegalNatureInfo {
    LegalNatureInfo {
        code: code.to_owned(),
        description: description.to_owned(),
        category: category.to_owned(),
    }
}

/// Whether the value is one of the 92 codes of the table (`legalNature.R3`, `R9`). Never fails.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    get(value).is_some()
}

/// The record of a code, or `None` when the value is not one of the 92 codes (`legalNature.R4`,
/// `C-NULL-1`). Never fails.
#[must_use]
pub fn get(value: &str) -> Option<LegalNatureInfo> {
    let code = canonical("legalNature.get", value).ok()?;
    LEGAL_NATURE_LEGAL_NATURE
        .iter()
        .find(|row| row.0 == code)
        .map(info)
}

/// The name of a code, or `None` when the value is not one of the 92 codes (`legalNature.R4`).
#[must_use]
pub fn get_description(value: &str) -> Option<String> {
    get(value).map(|found| found.description)
}

/// Masks the code as `NNN-D` (`legalNature.R12`). Checks the shape only, not the table.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value breaks `legalNature.R8`.
pub fn format(value: &str) -> Result<String, Error> {
    Ok(mask(MASK, &canonical("legalNature.format", value)?))
}

/// The 4-digit canonical form (`legalNature.R12`). Checks the shape only, not the table.
///
/// # Errors
///
/// As [`format()`].
pub fn parse(value: &str) -> Result<String, Error> {
    canonical("legalNature.parse", value)
}

/// One of the 92 codes, in the canonical form (`legalNature.R13`). Test data only.
#[must_use]
pub fn generate() -> String {
    let rows = u32::try_from(LEGAL_NATURE_LEGAL_NATURE.len()).unwrap_or(0);
    let row = usize::try_from(random::below(rows)).unwrap_or(0);
    LEGAL_NATURE_LEGAL_NATURE
        .get(row)
        .map_or("1015", |&(code, _, _)| code)
        .to_owned()
}

/// The 92 codes, in ascending code order (`legalNature.R5`, `R14`).
#[must_use]
pub fn list() -> Vec<LegalNatureInfo> {
    LEGAL_NATURE_LEGAL_NATURE.iter().map(info).collect()
}

/// The codes of one category, the first digit, in code order (`legalNature.R10`, `R14`). The
/// category is trimmed (`legalNature.R6`).
///
/// # Errors
///
/// [`ErrorKind::InvalidArgument`](crate::ErrorKind::InvalidArgument) with field `category` for anything
/// that is not `1` to `5`.
pub fn list_by_category(category: &str) -> Result<Vec<LegalNatureInfo>, Error> {
    let digit = trim(category);
    if !LEGAL_NATURE_CATEGORIES.iter().any(|&(key, _)| key == digit) {
        return Err(invalid_argument(
            "legalNature.listByCategory",
            "category",
            "legalNature.R10",
            "category must be 1, 2, 3, 4 or 5",
        ));
    }
    Ok(LEGAL_NATURE_LEGAL_NATURE
        .iter()
        .filter(|row| row.2 == digit)
        .map(info)
        .collect())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn accepts_the_printed_codes_with_any_separators() {
        for v in ["206-2", "2062", "20 62", "-2062-", " 1015 ", "2--062"] {
            assert!(is_valid(v), "{v}");
        }
        assert!(is_valid(&format!("2062{}", " ".repeat(252))));
    }

    #[test]
    fn rejects_other_codes_and_shapes() {
        for v in [
            "2063",
            "1014",
            "206",
            "20620",
            "206/2",
            "２０６２",
            "2062é",
            "",
            "20\n62",
        ] {
            assert!(!is_valid(v), "{v}");
        }
        assert!(!is_valid(&format!("2062{}", " ".repeat(253))));
    }

    #[test]
    fn gets_the_record_and_the_name() {
        let found = get("206-2").unwrap();
        assert_eq!(found.code, "2062");
        assert_eq!(found.category, "2");
        assert_eq!(
            get_description("5037").unwrap(),
            "Outras Instituições Extraterritoriais"
        );
        assert!(get("2063").is_none());
        assert!(get_description("").is_none());
    }

    #[test]
    fn formats_and_parses_with_the_r8_rule() {
        assert_eq!(format(" 2 0 6 2 ").unwrap(), "206-2");
        assert_eq!(format("1014").unwrap(), "101-4");
        assert_eq!(parse("206-2").unwrap(), "2062");
        let error = format("206").unwrap_err();
        assert_eq!(error.rule, "legalNature.R8");
        assert_eq!(parse("206/2").unwrap_err().rule, "legalNature.R8");
    }

    #[test]
    fn generates_valid_codes_and_lists_in_order() {
        for _ in 0..50 {
            assert!(is_valid(&generate()));
        }
        let all = list();
        assert_eq!(all.len(), 92);
        assert!(all.windows(2).all(|w| w[0].code < w[1].code));
    }

    #[test]
    fn lists_one_category_and_rejects_others() {
        let fives: Vec<String> = list_by_category("5")
            .unwrap()
            .into_iter()
            .map(|i| i.code)
            .collect();
        assert_eq!(fives, ["5010", "5029", "5037"]);
        assert_eq!(list_by_category(" 4 ").unwrap().len(), 6);
        for bad in ["6", "", "10", "01", "１"] {
            let error = list_by_category(bad).unwrap_err();
            assert_eq!(error.rule, "legalNature.R10");
            assert_eq!(error.field, Some("category"));
        }
    }
}
