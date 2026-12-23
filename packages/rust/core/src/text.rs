//! Text helpers (`text.R1`-`text.R5`, DEC-271). A value is kept as it came in: no trim, no alphabet check.
//!
//! ```
//! use brasil_interface::text;
//! assert_eq!(text::capitalize("josé da silva").unwrap(), "José da silva");
//! assert_eq!(text::remove_accents("ação").unwrap(), "acao");
//! ```

use crate::Error;
use crate::error::invalid_input;

/// The value's length cap, in code points (C-NORM-8, DEC-271).
const MAX_CHARS: usize = 256;
/// The letters of the case table (C-NORM-10), lower case and upper case in the same order.
const LOWER: &str = "abcdefghijklmnopqrstuvwxyzáàâãäçéêíóôõúü";
const UPPER: &str = "ABCDEFGHIJKLMNOPQRSTUVWXYZÁÀÂÃÄÇÉÊÍÓÔÕÚÜ";
/// The accented letters of the table, and the base letter each folds to (C-NORM-10).
const ACCENTED: &str = "áàâãäçéêíóôõúüÁÀÂÃÄÇÉÊÍÓÔÕÚÜ";
const BASE: &str = "aaaaaceeiooouuAAAAACEEIOOOUU";

/// The value when it is at most 256 code points (`text.R5`).
fn checked<'a>(function: &'static str, value: &'a str) -> Result<&'a str, Error> {
    if value.chars().count() > MAX_CHARS {
        return Err(invalid_input(function, "text.R5"));
    }
    Ok(value)
}

/// The first letter in upper case, the rest unchanged (`text.R1`, `R2`, `R4`).
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) for a value over 256 code points (`text.R5`).
pub fn capitalize(value: &str) -> Result<String, Error> {
    let s = checked("text.capitalize", value)?;
    let mut chars = s.chars();
    Ok(chars.next().map_or_else(String::new, |first| {
        let upper = LOWER
            .chars()
            .zip(UPPER.chars())
            .find(|(lower, _)| *lower == first)
            .map_or(first, |(_, upper)| upper);
        format!("{upper}{}", chars.as_str())
    }))
}

/// The value with the accents of the table folded to their base letter (`text.R3`, `R4`).
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) for a value over 256 code points (`text.R5`).
pub fn remove_accents(value: &str) -> Result<String, Error> {
    let s = checked("text.removeAccents", value)?;
    Ok(s.chars()
        .map(|c| {
            ACCENTED
                .chars()
                .zip(BASE.chars())
                .find(|(accented, _)| *accented == c)
                .map_or(c, |(_, base)| base)
        })
        .collect())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_value_over_the_cap_is_refused_by_code_points() {
        let astral = "😀".repeat(MAX_CHARS);
        assert_eq!(remove_accents(&astral).unwrap(), astral);
        let too_long = "😀".repeat(MAX_CHARS + 1);
        assert_eq!(remove_accents(&too_long).unwrap_err().rule, "text.R5");
    }
}
