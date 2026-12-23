//! Service list subitem, `N.NN`: the 200 subitems with a wording (`serviceItem.R1`-`serviceItem.R3`).
//!
//! ```
//! use brasil_interface::service_item;
//! assert!(service_item::is_valid("1.01"));
//! assert_eq!(service_item::get(" 1.02 ").unwrap().description, "Programação.");
//! ```

use crate::generated_service_item_subitems::SERVICE_ITEM_SUBITEMS;
use crate::norm::{self, bounded};

/// Result of [`get`] (`serviceItem.R3`).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ServiceItemInfo {
    /// The subitem code in the `N.NN` form.
    pub code: String,
    /// The wording in force.
    pub description: String,
}

/// Drop the spaces, then check `N.NN`: item 1 to 40 with no leading zero, a dot, two digits
/// (`serviceItem.R1`). Any other value gives `None`.
fn canonical(value: &str) -> Option<String> {
    let bare: String = bounded(value)?.chars().filter(|c| *c != ' ').collect();
    let (item, sub) = bare.split_once('.')?;
    let item_ok = norm::all_digits(item)
        && !item.starts_with('0')
        && matches!(item.parse::<u8>(), Ok(1..=40));
    let sub_ok = sub.len() == 2 && norm::all_digits(sub);
    (item_ok && sub_ok).then_some(bare)
}

/// Whether `value` is one of the 200 subitems with a wording (`serviceItem.R2`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    get(value).is_some()
}

/// The record of a subitem (`serviceItem.R3`), or `None` when the value is not one of the 200
/// subitems with a wording, malformed values included (`C-NULL-1`). Never fails.
#[must_use]
pub fn get(value: &str) -> Option<ServiceItemInfo> {
    let code = canonical(value)?;
    SERVICE_ITEM_SUBITEMS
        .iter()
        .find(|row| row.0 == code)
        .map(|&(code, description)| ServiceItemInfo {
            code: code.to_owned(),
            description: description.to_owned(),
        })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn checks_the_table() {
        for v in ["1.01", "40.01", "1.03", " 1.02 ", "1. 02"] {
            assert!(is_valid(v), "{v}");
        }
        for v in [
            "3.01",
            "01.01",
            "41.01",
            "1.1",
            "1.0100",
            "1-01",
            "1.0a",
            "１.０１",
            "1.01.",
            "+1.01",
            "",
        ] {
            assert!(!is_valid(v), "{v}");
        }
        assert!(!is_valid(&format!("1.01{}", " ".repeat(253))));
    }

    #[test]
    fn gets_the_record() {
        let info = get("1.01").unwrap();
        assert_eq!(info.code, "1.01");
        assert_eq!(info.description, "Análise e desenvolvimento de sistemas.");
        assert!(
            get("1.03")
                .unwrap()
                .description
                .starts_with("Processamento, armazenamento")
        );
        assert!(get("3.01").is_none());
        assert!(get("01.01").is_none());
        assert!(get("41.01").is_none());
        assert!(get("").is_none());
    }
}
