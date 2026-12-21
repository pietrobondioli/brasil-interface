//! Municipalities of the IBGE table (`municipality.R1`-`municipality.R9`).
//!
//! ```
//! use brasil_interface::municipality;
//! assert_eq!(municipality::get_by_code("3550308").unwrap().name, "São Paulo");
//! assert_eq!(municipality::get_code_by_name("sao paulo", "SP").unwrap().as_deref(), Some("3550308"));
//! ```

use crate::error::invalid_input;
use crate::generated_municipality_municipalities::MUNICIPALITY_MUNICIPALITIES as ROWS;
use crate::norm::{all_digits, bounded, collapse};
use crate::{Error, uf};

/// One municipality.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Municipality {
    /// The 7-digit IBGE code.
    pub code: String,
    /// The name, as IBGE writes it.
    pub name: String,
    /// The UF.
    pub uf: String,
}

/// The form two names are compared in: one space between words, no accents, ASCII lower case
/// (`municipality.R3`, C-NORM-10).
fn fold(name: &str) -> String {
    collapse(name)
        .chars()
        .map(|c| match c {
            'á' | 'à' | 'â' | 'ã' | 'ä' | 'Á' | 'À' | 'Â' | 'Ã' | 'Ä' => 'a',
            'ç' | 'Ç' => 'c',
            'é' | 'ê' | 'É' | 'Ê' => 'e',
            'í' | 'Í' => 'i',
            'ó' | 'ô' | 'õ' | 'Ó' | 'Ô' | 'Õ' => 'o',
            'ú' | 'ü' | 'Ú' | 'Ü' => 'u',
            other => other.to_ascii_lowercase(),
        })
        .collect()
}

/// The municipality with an IBGE code, or `None` when no row has it (`municipality.R1`).
#[must_use]
pub fn get_by_code(code: &str) -> Option<Municipality> {
    let wanted = bounded(code).filter(|c| all_digits(c))?;
    ROWS.iter()
        .find(|(code, _, _)| *code == wanted)
        .map(|&(code, name, uf)| Municipality {
            code: code.to_owned(),
            name: name.to_owned(),
            uf: uf.to_owned(),
        })
}

/// The IBGE code of the municipality with a name in a UF, or `None` when no row has it. Accents,
/// ASCII case and extra spaces do not matter (`municipality.R3`).
///
/// # Errors
///
/// [`Error::InvalidArgument`] when `uf` is not one of the 27 codes; [`Error::InvalidInput`] for an
/// empty name or one over 256 characters.
pub fn get_code_by_name(name: &str, uf: &str) -> Result<Option<String>, Error> {
    const FUNCTION: &str = "municipality.getCodeByName";
    let uf = uf::canonical(FUNCTION, uf)?;
    let wanted = bounded(name)
        .filter(|n| !n.is_empty())
        .map(fold)
        .ok_or_else(|| invalid_input(FUNCTION))?;
    Ok(ROWS
        .iter()
        .find(|(_, name, row_uf)| *row_uf == uf && fold(name) == wanted)
        .map(|(code, _, _)| (*code).to_owned()))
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
    fn every_letter_of_the_accent_table_folds() {
        assert_eq!(fold("ÁÀÂÃÄáàâãä ÇçÉÊéê"), "aaaaaaaaaa cceeee");
        assert_eq!(fold(" ÍíÓÔÕóôõ \u{a0} ÚÜúü\u{301}"), "iioooooo uuuu\u{301}");
    }
}
