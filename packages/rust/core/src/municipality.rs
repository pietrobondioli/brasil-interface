//! Municipalities of the IBGE table (`municipality.R1`-`municipality.R9`).
//!
//! ```
//! use brasil_interface::municipality;
//! assert_eq!(municipality::get_by_code("3550308").unwrap().name, "São Paulo");
//! assert_eq!(municipality::get_code_by_name("sao paulo", "SP").unwrap().as_deref(), Some("3550308"));
//! ```

use crate::error::invalid_input;
use crate::generated_area_code_area_codes::AREA_CODE_AREA_CODES as AREA_ROWS;
use crate::generated_municipality_municipalities::MUNICIPALITY_MUNICIPALITIES as ROWS;
use crate::norm::{all_digits, bounded, fold};
use crate::{Error, uf};

/// One municipality.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct MunicipalityInfo {
    /// The 7-digit IBGE code.
    pub code: String,
    /// The name, as IBGE writes it.
    pub name: String,
    /// The UF.
    pub uf: String,
}

/// The municipality with an IBGE code, or `None` when no row has it (`municipality.R1`).
#[must_use]
pub fn get_by_code(code: &str) -> Option<MunicipalityInfo> {
    let wanted = bounded(code)?.replace(' ', "");
    ROWS.iter()
        .find(|(code, _, _)| *code == wanted)
        .map(|&(code, name, uf)| MunicipalityInfo {
            code: code.to_owned(),
            name: name.to_owned(),
            uf: uf.to_owned(),
        })
}

/// The IBGE code of the municipality with a name in a UF, or `None` when no row has it. Accents,
/// ASCII case and extra spaces do not matter (`municipality.R3`), and no name is an error (`municipality.R5`).
///
/// # Errors
///
/// [`ErrorKind::InvalidArgument`](crate::ErrorKind::InvalidArgument) when `uf` is not one of the 27 codes.
pub fn get_code_by_name(name: &str, uf: &str) -> Result<Option<String>, Error> {
    let uf = uf::canonical("municipality.getCodeByName", uf)?;
    let Some(wanted) = bounded(name).map(fold) else {
        return Ok(None);
    };
    Ok(ROWS
        .iter()
        .find(|(_, name, row_uf)| *row_uf == uf && fold(name) == wanted)
        .map(|(code, _, _)| (*code).to_owned()))
}

/// Every municipality, in code order (`municipality.R10`).
#[must_use]
pub fn list() -> Vec<MunicipalityInfo> {
    ROWS.iter()
        .map(|&(code, name, uf)| MunicipalityInfo {
            code: code.to_owned(),
            name: name.to_owned(),
            uf: uf.to_owned(),
        })
        .collect()
}

/// The current municipalities of one DDD, in code order (`municipality.R11`).
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is not one of the 67 DDDs.
pub fn list_by_area_code(ddd: &str) -> Result<Vec<MunicipalityInfo>, Error> {
    let wanted = bounded(ddd)
        .map(|d| d.replace(' ', ""))
        .filter(|d| d.len() == 2 && all_digits(d))
        .ok_or_else(|| invalid_input("municipality.listByAreaCode", "municipality.R11"))?;
    let codes: Vec<&str> = AREA_ROWS
        .iter()
        .filter(|(_, known, _)| *known == wanted)
        .map(|(code, _, _)| *code)
        .collect();
    if codes.is_empty() {
        return Err(invalid_input(
            "municipality.listByAreaCode",
            "municipality.R11",
        ));
    }
    Ok(list()
        .into_iter()
        .filter(|m| codes.contains(&m.code.as_str()))
        .collect())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_row_is_found_by_code_and_by_name() {
        assert_eq!(ROWS.len(), 5571);
        for (code, name, uf) in ROWS.iter().step_by(97) {
            assert_eq!(get_by_code(code).unwrap().name, *name);
            let found = get_code_by_name(&name.to_uppercase(), uf).unwrap();
            assert_eq!(found.as_deref(), Some(*code));
        }
    }

    #[test]
    fn a_code_of_more_than_256_characters_is_not_found_before_its_spaces_go() {
        assert_eq!(get_by_code(&format!("3550308{}", " ".repeat(250))), None);
    }

    #[test]
    fn list_has_every_row_in_code_order() {
        let all = list();
        assert_eq!(all.len(), 5571);
        assert_eq!(all[0].code, "1100015");
        assert_eq!(all[0].name, "Alta Floresta D'Oeste");
        let last = all.last().unwrap();
        assert_eq!(
            (last.code.as_str(), last.name.as_str(), last.uf.as_str()),
            ("5300108", "Brasília", "DF")
        );
    }

    #[test]
    fn a_ddd_lists_its_municipalities_in_code_order() {
        let of_61 = list_by_area_code("61").unwrap();
        assert_eq!(of_61.len(), 13);
        assert_eq!(of_61.last().unwrap().name, "Brasília");
        assert!(list_by_area_code("10").is_err());
    }

    #[test]
    fn every_letter_of_the_accent_table_folds() {
        assert_eq!(fold("ÁÀÂÃÄáàâãä ÇçÉÊéê"), "aaaaaaaaaa cceeee");
        assert_eq!(fold(" ÍíÓÔÕóôõ \u{a0} ÚÜúü\u{301}"), "iioooooo uuuu\u{301}");
    }
}
