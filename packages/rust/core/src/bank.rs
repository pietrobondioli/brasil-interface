//! Bank: the participants of the Brazilian payment system (STR), found by clearing code or ISPB
//! (`bank.R1`-`bank.R8`).
//!
//! ```
//! use brasil_interface::bank;
//! assert_eq!(bank::get_by_code("001").unwrap().short_name, "BCO DO BRASIL S.A.");
//! assert_eq!(bank::list().len(), 474);
//! ```

use crate::generated_bank_banks::{BANK_BANKS, BankBanksRow};
use crate::norm::{all_digits, bounded};

/// One participant, as the lookups and [`list`] return it (`bank.R8`).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct BankInfo {
    /// The 8-digit ISPB.
    pub ispb: &'static str,
    /// The short name (`Nome_Reduzido`).
    pub short_name: &'static str,
    /// The 3-digit clearing code, or `None` when the participant has none (DEC-110).
    pub code: Option<&'static str>,
    /// Whether the participant takes part in the clearing house (`Sim`).
    pub participates_in_compe: bool,
    /// The main access, `RSFN` or `Internet`.
    pub main_access: &'static str,
    /// The full name (`Nome_Extenso`).
    pub full_name: &'static str,
    /// The start of operation, an ISO date `YYYY-MM-DD`.
    pub start_date: &'static str,
}

fn info(
    (ispb, short_name, code, compe, main_access, full_name, start_date): BankBanksRow,
) -> BankInfo {
    BankInfo {
        ispb,
        short_name,
        code,
        participates_in_compe: compe == "Sim",
        main_access,
        full_name,
        start_date,
    }
}

/// A key of exactly `len` ASCII digits after trimming, or `None` (C-NULL-1).
fn key(value: &str, len: usize) -> Option<String> {
    let s = bounded(value)?.replace(' ', "");
    (s.len() == len && all_digits(&s)).then_some(s)
}

/// The participant with this 3-digit clearing code, or `None`. A key that is not 3 digits gives `None`.
#[must_use]
pub fn get_by_code(code: &str) -> Option<BankInfo> {
    let wanted = key(code, 3)?;
    BANK_BANKS
        .iter()
        .copied()
        .find(|row| row.2 == Some(wanted.as_str()))
        .map(info)
}

/// The participant with this 8-digit ISPB, or `None`. A key that is not 8 digits gives `None`.
#[must_use]
pub fn get_by_ispb(ispb: &str) -> Option<BankInfo> {
    let wanted = key(ispb, 8)?;
    BANK_BANKS
        .iter()
        .copied()
        .find(|row| row.0 == wanted.as_str())
        .map(info)
}

/// All 474 participants, in ascending ISPB order (`bank.R7`).
#[must_use]
pub fn list() -> Vec<BankInfo> {
    BANK_BANKS.iter().copied().map(info).collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn finds_a_participant_by_code_or_ispb() {
        let by_code = get_by_code("001").unwrap();
        assert_eq!(by_code.ispb, "00000000");
        assert!(by_code.participates_in_compe);
        assert_eq!(get_by_ispb("00000208").unwrap().code, Some("070"));
        assert!(!get_by_ispb("00038121").unwrap().participates_in_compe);
    }

    #[test]
    fn a_key_of_the_wrong_length_or_with_a_letter_finds_nothing() {
        assert!(get_by_code("01").is_none());
        assert!(get_by_code("0a1").is_none());
        assert!(get_by_ispb("0000020").is_none());
        assert!(get_by_ispb("0000020a").is_none());
    }
}
