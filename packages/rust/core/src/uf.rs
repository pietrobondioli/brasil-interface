//! UF arguments and options (C-NORM-9).

use crate::Error;
use crate::error::invalid_argument;
use crate::norm::trim;

const UFS: [&str; 27] = [
    "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA", "PB", "PR",
    "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO",
];

/// The canonical UF: spaces at the ends and ASCII case do not matter.
pub fn canonical(function: &'static str, value: &str) -> Result<&'static str, Error> {
    let code = trim(value);
    UFS.into_iter()
        .find(|uf| uf.eq_ignore_ascii_case(code))
        .ok_or_else(|| {
            invalid_argument(function, "uf", "C-NORM-9", "uf is not one of the 27 codes")
        })
}
