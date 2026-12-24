//! DDD, the 2-digit area code, and the municipalities it covers (`areaCode.R1`-`areaCode.R8`).
//!
//! ```
//! use brasil_interface::area_code;
//! assert_eq!(area_code::get_by_municipality_code("3550308").as_deref(), Some("11"));
//! assert_eq!(area_code::get_info("42").unwrap().states, ["PR", "SC"]);
//! ```

use crate::error::invalid_input;
use crate::generated_area_code_area_codes::AREA_CODE_AREA_CODES as ROWS;
use crate::norm::{all_digits, bounded};
use crate::{Error, uf};

/// A DDD and the UFs it covers (`areaCode.R4`).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct AreaCodeInfo {
    /// The 2-digit DDD.
    pub ddd: String,
    /// The UFs, sorted, with no repeats: one or two.
    pub states: Vec<String>,
}

/// The value trimmed, with its ASCII spaces removed, when it is exactly `len` ASCII digits (C-NORM-2..4).
fn digits(value: &str, len: usize) -> Option<String> {
    let s: String = bounded(value)?.chars().filter(|c| *c != ' ').collect();
    (s.len() == len && all_digits(&s)).then_some(s)
}

/// The DDD of the current municipality with this 7-digit IBGE code, or `None` (`areaCode.R3`). Never fails.
#[must_use]
pub fn get_by_municipality_code(code: &str) -> Option<String> {
    let wanted = digits(code, 7)?;
    ROWS.iter()
        .find(|(known, _, _)| *known == wanted)
        .map(|(_, ddd, _)| (*ddd).to_owned())
}

/// The DDD and its UFs (`areaCode.R4`, `areaCode.R6`).
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is not one of the 67 DDDs (`areaCode.R1`).
pub fn get_info(ddd: &str) -> Result<AreaCodeInfo, Error> {
    let wanted = digits(ddd, 2).ok_or_else(|| invalid_input("areaCode.getInfo", "areaCode.R4"))?;
    let mut states: Vec<String> = ROWS
        .iter()
        .filter(|(_, known, _)| *known == wanted)
        .map(|(_, _, uf)| (*uf).to_owned())
        .collect();
    states.sort();
    states.dedup();
    if states.is_empty() {
        return Err(invalid_input("areaCode.getInfo", "areaCode.R1"));
    }
    Ok(AreaCodeInfo {
        ddd: wanted,
        states,
    })
}

/// The DDDs with a current municipality in the UF, sorted (`areaCode.R5`).
///
/// # Errors
///
/// [`ErrorKind::InvalidArgument`](crate::ErrorKind::InvalidArgument) when `uf` is not one of the 27 codes.
pub fn list_by_state(uf: &str) -> Result<Vec<String>, Error> {
    let state = uf::canonical("areaCode.listByState", uf)?;
    let mut ddds: Vec<String> = ROWS
        .iter()
        .filter(|(_, _, known)| *known == state)
        .map(|(_, ddd, _)| (*ddd).to_owned())
        .collect();
    ddds.sort();
    ddds.dedup();
    Ok(ddds)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::ErrorKind;

    #[test]
    fn a_ddd_with_two_states_lists_both() {
        assert_eq!(get_info(" 61 ").unwrap().states, ["DF", "GO"]);
        assert_eq!(list_by_state("sc").unwrap(), ["42", "47", "48", "49"]);
    }

    #[test]
    fn a_bad_ddd_is_invalid_input_and_a_bad_uf_is_invalid_argument() {
        assert_eq!(get_info("10").unwrap_err().rule, "areaCode.R1");
        assert_eq!(get_info("1").unwrap_err().kind, ErrorKind::InvalidInput);
        assert_eq!(get_info("1").unwrap_err().rule, "areaCode.R4");
        assert_eq!(
            list_by_state("XX").unwrap_err().kind,
            ErrorKind::InvalidArgument
        );
    }

    #[test]
    fn an_inner_space_is_removed_from_a_code_and_a_ddd() {
        assert_eq!(get_by_municipality_code("1100 015").as_deref(), Some("69"));
        assert_eq!(get_info("1 1").unwrap().ddd, "11");
        assert_eq!(get_by_municipality_code("2929750").as_deref(), Some("71"));
    }
}
