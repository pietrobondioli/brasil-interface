//! Federative units: the 26 states and the Federal District, by IBGE code, abbreviation, name,
//! region, time zone and capital (`state.R1`-`state.R13`).
//!
//! ```
//! use brasil_interface::state;
//! assert_eq!(state::get_name_by_code("35").as_deref(), Some("São Paulo"));
//! assert_eq!(state::get_timezone("sp").unwrap(), "-03:00");
//! assert_eq!(state::list_by_region("CO").unwrap().len(), 4);
//! ```

use crate::error::{invalid_argument, unsupported};
use crate::generated_data::STATE_REGIONS;
use crate::generated_state_states::{STATE_STATES, StateStatesRow};
use crate::norm::{all_digits, bounded, fold, trim};
use crate::{Error, uf};

/// One UF, as the lookups and [`list`] return it (`state.R1`).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct StateInfo {
    /// The 2-digit IBGE code.
    pub ibge_code: &'static str,
    /// The abbreviation, such as `SP`.
    pub uf: &'static str,
    /// The name, as IBGE writes it (`state.R2`).
    pub name: &'static str,
    /// The region code: `N`, `NE`, `SE`, `S` or `CO` (`state.R3`).
    pub region: &'static str,
}

/// One region (`state.R3`).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct RegionInfo {
    /// The code: `N`, `NE`, `SE`, `S` or `CO`.
    pub code: &'static str,
    /// The name, such as `Centro-Oeste`.
    pub name: &'static str,
}

const fn info((ibge_code, uf, name, region, _timezone, _capital): StateStatesRow) -> StateInfo {
    StateInfo {
        ibge_code,
        uf,
        name,
        region,
    }
}

/// The UF with this 2-digit IBGE code, or `None` when no row has it (`state.R4`).
#[must_use]
pub fn get_by_ibge_code(code: &str) -> Option<StateInfo> {
    let wanted = bounded(code).filter(|c| all_digits(c))?;
    STATE_STATES
        .iter()
        .copied()
        .find(|row| row.0 == wanted)
        .map(info)
}

/// The name of the UF with this 2-digit IBGE code, or `None` (`state.R2`, `state.R4`).
#[must_use]
pub fn get_name_by_code(code: &str) -> Option<String> {
    get_by_ibge_code(code).map(|state| state.name.to_owned())
}

/// The IBGE code of the UF with this name, or `None`. Accents, ASCII case and extra spaces do not
/// matter, and a partial name is no match (`state.R7`).
#[must_use]
pub fn get_code_by_name(name: &str) -> Option<String> {
    let wanted = fold(bounded(name)?);
    STATE_STATES
        .iter()
        .find(|row| fold(row.2) == wanted)
        .map(|row| row.0.to_owned())
}

/// The UTC offset of a UF, as `-HH:MM` (`state.R12`). `AM` has two offsets, split by a line with
/// no municipality table, so it is `unsupported` (`state.R11`).
///
/// # Errors
///
/// [`ErrorKind::InvalidArgument`](crate::ErrorKind::InvalidArgument) with field `uf` when `uf` is
/// not one of the 27 codes (`state.R5`), and [`ErrorKind::Unsupported`](crate::ErrorKind::Unsupported)
/// for `AM` (`state.R11`).
pub fn get_timezone(uf: &str) -> Result<String, Error> {
    let uf = uf::canonical("state.getTimezone", uf)
        .map_err(|e| invalid_argument("state.getTimezone", "uf", "state.R5", e.message))?;
    STATE_STATES
        .iter()
        .find(|row| row.1 == uf)
        .and_then(|row| row.4)
        .map(str::to_owned)
        .ok_or_else(|| {
            unsupported(
                "state.getTimezone",
                "state.R11",
                "AM has two time zones and no table for the split",
            )
        })
}

/// The capital of a UF, as a municipality name, such as `Brasília` for `DF` (`state.R13`).
///
/// # Errors
///
/// [`ErrorKind::InvalidArgument`](crate::ErrorKind::InvalidArgument) with field `uf` when `uf` is
/// not one of the 27 codes (`state.R5`).
pub fn get_capital(uf: &str) -> Result<String, Error> {
    let uf = uf::canonical("state.getCapital", uf)
        .map_err(|e| invalid_argument("state.getCapital", "uf", "state.R5", e.message))?;
    STATE_STATES
        .iter()
        .find(|row| row.1 == uf)
        .map(|row| row.5.to_owned())
        .ok_or_else(|| {
            invalid_argument(
                "state.getCapital",
                "uf",
                "state.R5",
                "uf is not one of the 27 codes",
            )
        })
}

/// All 27 UFs, in IBGE code order (`state.R1`, `state.R3`).
#[must_use]
pub fn list() -> Vec<StateInfo> {
    STATE_STATES.iter().copied().map(info).collect()
}

/// The UFs of one region, in IBGE code order. The region is `N`, `NE`, `SE`, `S` or `CO`; spaces
/// at the ends and ASCII case do not matter.
///
/// # Errors
///
/// [`ErrorKind::InvalidArgument`](crate::ErrorKind::InvalidArgument) with field `region` when the
/// region is none of the five codes (`state.R6`).
pub fn list_by_region(region: &str) -> Result<Vec<StateInfo>, Error> {
    let wanted = trim(region);
    let code = STATE_REGIONS
        .iter()
        .map(|&(code, _)| code)
        .find(|code| code.eq_ignore_ascii_case(wanted))
        .ok_or_else(|| {
            invalid_argument(
                "state.listByRegion",
                "region",
                "state.R6",
                "region is not one of the 5 codes",
            )
        })?;
    Ok(STATE_STATES
        .iter()
        .filter(|row| row.3 == code)
        .copied()
        .map(info)
        .collect())
}

/// The five regions, in code order (`state.R3`).
#[must_use]
pub fn get_regions() -> Vec<RegionInfo> {
    STATE_REGIONS
        .iter()
        .map(|&(code, name)| RegionInfo { code, name })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn kind_of<T>(result: Result<T, Error>) -> Option<crate::ErrorKind> {
        result.err().map(|error| error.kind)
    }

    #[test]
    fn list_has_the_27_ufs_in_code_order() {
        let states = list();
        assert_eq!(states.len(), 27);
        assert!(
            states
                .windows(2)
                .all(|pair| pair[0].ibge_code < pair[1].ibge_code)
        );
        assert_eq!(states[0].uf, "RO");
        assert_eq!(states[26].uf, "DF");
    }

    #[test]
    fn a_code_is_two_digits_within_the_cap() {
        assert_eq!(get_by_ibge_code(" 35 ").unwrap().uf, "SP");
        assert_eq!(get_by_ibge_code("SP"), None);
        assert_eq!(get_by_ibge_code(&"3".repeat(257)), None);
        assert_eq!(get_name_by_code("12").as_deref(), Some("Acre"));
        assert_eq!(get_name_by_code("99"), None);
    }

    #[test]
    fn names_ignore_accents_case_and_repeated_spaces() {
        assert_eq!(get_code_by_name("  rondonia ").as_deref(), Some("11"));
        assert_eq!(get_code_by_name("sao  paulo").as_deref(), Some("35"));
        assert_eq!(get_code_by_name("Par"), None);
        assert_eq!(get_code_by_name("   "), None);
        assert_eq!(get_code_by_name(&"a".repeat(257)), None);
    }

    #[test]
    fn timezones_follow_the_rules_and_raise_for_am_and_unknown_ufs() {
        assert_eq!(get_timezone("AC").unwrap(), "-05:00");
        assert_eq!(get_timezone(" rr ").unwrap(), "-04:00");
        assert_eq!(get_timezone("BA").unwrap(), "-03:00");
        assert_eq!(
            kind_of(get_timezone("AM")),
            Some(crate::ErrorKind::Unsupported)
        );
        assert_eq!(
            kind_of(get_timezone("XX")),
            Some(crate::ErrorKind::InvalidArgument)
        );
    }

    #[test]
    fn capitals_come_from_the_table_am_included_and_unknown_ufs_raise() {
        assert_eq!(get_capital("SP").unwrap(), "São Paulo");
        assert_eq!(get_capital(" df ").unwrap(), "Brasília");
        assert_eq!(get_capital("AC").unwrap(), "Rio Branco");
        assert_eq!(get_capital("AM").unwrap(), "Manaus");
        assert_eq!(
            kind_of(get_capital("XX")),
            Some(crate::ErrorKind::InvalidArgument)
        );
    }

    #[test]
    fn regions_filter_the_ufs_and_reject_other_codes() {
        let north: Vec<&str> = list_by_region("n").unwrap().iter().map(|s| s.uf).collect();
        assert_eq!(north, ["RO", "AC", "AM", "RR", "PA", "AP", "TO"]);
        assert_eq!(list_by_region("SE").unwrap().len(), 4);
        assert_eq!(
            kind_of(list_by_region("X")),
            Some(crate::ErrorKind::InvalidArgument)
        );
        let regions: Vec<&str> = get_regions().iter().map(|r| r.code).collect();
        assert_eq!(regions, ["CO", "N", "NE", "S", "SE"]);
    }

    #[test]
    fn region_and_uf_arguments_have_no_length_cap() {
        let padded_region = format!("N{}", " ".repeat(300));
        assert_eq!(list_by_region(&padded_region).unwrap().len(), 7);
        let padded_uf = format!("SP{}", " ".repeat(300));
        assert_eq!(uf::canonical("state.test", &padded_uf).unwrap(), "SP");
    }

    #[test]
    fn an_ibge_code_over_the_cap_is_none() {
        assert_eq!(get_by_ibge_code(&format!("35{}", " ".repeat(300))), None);
    }
}
