//! CEP, the Brazilian postal code: 8 digits, shown as `00000-000` (`cep.R1`-`cep.R7`).
//!
//! ```
//! use brasil_interface::cep;
//! assert!(cep::is_valid("01311-000"));
//! assert_eq!(cep::format("01310100").unwrap(), "01310-100");
//! ```

use crate::check::text;
use crate::error::{invalid_input, out_of_range, unsupported};
use crate::generated_cep_cep_ranges::CEP_CEP_RANGES as RANGES;
use crate::norm::{bounded, mask};
use crate::{Error, random};

const SEPARATORS: [char; 3] = ['.', '-', ' '];
const MASK: &str = "ddddd-ddd";

/// Options for [`generate_with`]. The default is the plain 8 digits.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct GenerateOptions {
    /// Return the masked form `00000-000`.
    pub formatted: bool,
}

/// Trim, drop the separators, then check the characters (`cep.R2` for punctuation, `cep.R3` for
/// letters and other digits) before the length (`cep.R1`). Each error names the rule that failed.
fn canonical(function: &'static str, value: &str) -> Result<String, Error> {
    let trimmed = bounded(value).ok_or_else(|| invalid_input(function, "cep.R1"))?;
    let digits: String = trimmed
        .chars()
        .filter(|c| !SEPARATORS.contains(c))
        .collect();
    if let Some(bad) = digits.chars().find(|c| !c.is_ascii_digit()) {
        let rule = if bad.is_alphanumeric() {
            "cep.R3"
        } else {
            "cep.R2"
        };
        return Err(invalid_input(function, rule));
    }
    if digits.len() == 8 {
        Ok(digits)
    } else {
        Err(invalid_input(function, "cep.R1"))
    }
}

/// Whether `value` has the shape of a CEP: 8 digits after normalisation (`cep.R1`-`cep.R5`).
///
/// Never fails: any bad value gives `false`. A CEP has no check digit, so existence is not checked.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    canonical("cep.isValid", value).is_ok()
}

/// Mask a CEP as `00000-000` (`cep.R6`). Checks the shape only.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is not 8 digits after normalisation.
pub fn format(value: &str) -> Result<String, Error> {
    Ok(mask(MASK, &canonical("cep.format", value)?))
}

/// A random 8-digit CEP in canonical form. Test data only: it may be a real CEP (`cep.R7`).
#[must_use]
pub fn generate() -> String {
    generate_with(GenerateOptions::default())
}

/// [`generate`] with options (`cep.R7`, `cep.R8`). Test data only.
#[must_use]
pub fn generate_with(options: GenerateOptions) -> String {
    let digits = text(&random::digits(8));
    if options.formatted {
        mask(MASK, &digits)
    } else {
        digits
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::error::invalid_input;

    #[test]
    fn checks_shape_only() {
        for v in [
            "01311-000",
            "01311000",
            " 01310-100 ",
            "01310 100",
            "00000000",
        ] {
            assert!(is_valid(v), "{v}");
        }
        for v in [
            "",
            "   ",
            "1310100",
            "013101000",
            "01310/100",
            "01310-10a",
            "０１３１０１００",
        ] {
            assert!(!is_valid(v), "{v}");
        }
    }

    #[test]
    fn cap_counts_the_raw_value() {
        let long = format!("01311-000{}", " ".repeat(247));
        assert!(is_valid(&long));
        assert!(!is_valid(&format!("{long} ")));
        assert!(!is_valid(&format!("{long}😀")));
    }

    #[test]
    fn formats_and_rejects_bad_shape() {
        assert_eq!(format("01311000").unwrap(), "01311-000");
        assert_eq!(format(" 01310-100 ").unwrap(), "01310-100");
        assert_eq!(
            format("1310100"),
            Err(invalid_input("cep.format", "cep.R1"))
        );
        assert_eq!(format(""), Err(invalid_input("cep.format", "cep.R1")));
        assert_eq!(
            format("01310/100"),
            Err(invalid_input("cep.format", "cep.R2"))
        );
        assert_eq!(
            format("01310-10a"),
            Err(invalid_input("cep.format", "cep.R3"))
        );
        assert_eq!(
            format("０１３１０１００"),
            Err(invalid_input("cep.format", "cep.R3"))
        );
    }

    #[test]
    fn generates_valid_values_in_both_forms() {
        for _ in 0..200 {
            assert!(is_valid(&generate()));
            let masked = generate_with(GenerateOptions { formatted: true });
            assert_eq!(masked.len(), 9);
            assert!(is_valid(&masked));
            assert_eq!(format(&masked).unwrap(), masked);
        }
    }
}

/// The UF that owns a CEP's range (`cep.R19`).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct CepState {
    /// The 2-letter abbreviation (sigla).
    pub uf: &'static str,
}

/// The canonical form of a CEP: 8 digits, no mask (`cep.R16`).
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value has the wrong shape.
pub fn parse(value: &str) -> Result<String, Error> {
    canonical("cep.parse", value)
}

/// The UF of a CEP, from the ranges of each UF (`cep.R18`-`cep.R22`).
///
/// # Errors
///
/// `invalid_input` for a wrong shape, `out_of_range` for `00000000` to `00999999` (`cep.R21`), and
/// `unsupported` for a CEP in a range with no UF (`cep.R20`).
pub fn get_state(value: &str) -> Result<CepState, Error> {
    let s = canonical("cep.getState", value)?;
    if s.as_str() < "01000000" {
        return Err(out_of_range(
            "cep.getState",
            "cep.R21",
            "00000000 to 00999999 is out of range",
        ));
    }
    // The table covers 01000000 to 99999999 with no gap (cep.R22), so one row always matches.
    let uf = RANGES
        .iter()
        .find(|(start, end, _, _)| *start <= s.as_str() && s.as_str() <= *end)
        .map_or("", |row| row.2);
    if uf.is_empty() {
        return Err(unsupported(
            "cep.getState",
            "cep.R20",
            "no UF for this CEP range",
        ));
    }
    Ok(CepState { uf })
}
