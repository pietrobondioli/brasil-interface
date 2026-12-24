//! Vehicle identification number (VIN): 17 characters, with a model year code in position 10
//! (`vin.R1`-`vin.R4`). In strict mode the 9th position must also match the check digit
//! (`vin.R6`-`vin.R8`).
//!
//! ```
//! use brasil_interface::vin::{self, IsValidOptions, Mode};
//! assert!(vin::is_valid("SGZCZ43D13S812715"));
//! let strict = IsValidOptions { mode: Mode::Strict };
//! assert!(!vin::is_valid_with("SGZCZ43D13S812715", strict));
//! assert!(vin::is_valid_with("5GZCZ43D13S812715", strict));
//! ```

use crate::Error;
use crate::check::{remainder, weighted};
use crate::error::invalid_input;
use crate::explain::{Outcome, Recorder, Trace};
use crate::norm::{Shape, canonical as normalise};

const SHAPE: Shape = Shape {
    separators: &[' '],
    alnum: true,
    lengths: &[17],
    rule: "vin.R1",
    steps: None,
};
/// The characters a VIN uses: no I, O or Q (`vin.R2`).
const ALPHABET: &str = "ABCDEFGHJKLMNPRSTUVWXYZ0123456789";
/// The model year codes of position 10: no U, Z or 0 (`vin.R4`).
const MODEL_YEARS: &str = "ABCDEFGHJKLMNPRSTVWXY123456789";
/// Weights of positions 1 to 17. Position 9 has weight 0 (`vin.R7`).
const WEIGHTS: [u32; 17] = [8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2];

/// How strictly a VIN is read (`vin.R5`, `vin.R6`).
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub enum Mode {
    /// The 9th position is not checked.
    #[default]
    Permissive,
    /// The 9th position must equal the check digit.
    Strict,
}

/// Options for [`is_valid_with`]. The default is [`Mode::Permissive`].
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct IsValidOptions {
    /// The check mode.
    pub mode: Mode,
}

/// Trim, drop the spaces, fold ASCII case, then check the length (`vin.R1`) and the alphabet
/// (`vin.R2`).
fn canonical(function: &'static str, value: &str) -> Result<String, Error> {
    let s = normalise(function, value, &SHAPE)?;
    if s.chars().all(|c| ALPHABET.contains(c)) {
        Ok(s)
    } else {
        Err(invalid_input(function, "vin.R2"))
    }
}

/// The value of one character in the check sum (`vin.R8`). Digits are their own value. Only
/// characters of [`ALPHABET`] reach this.
fn transliterate(c: char) -> u32 {
    match c {
        'A' | 'J' => 1,
        'B' | 'K' | 'S' => 2,
        'C' | 'L' | 'T' => 3,
        'D' | 'M' | 'U' => 4,
        'E' | 'N' | 'V' => 5,
        'F' | 'W' => 6,
        'G' | 'P' | 'X' => 7,
        'H' | 'Y' => 8,
        'R' | 'Z' => 9,
        _ => c.to_digit(10).unwrap_or(0),
    }
}

/// The 9th character that `strict` mode asks for (`vin.R7`, `vin.R8`).
fn check_char(s: &str, t: &mut impl Trace) -> char {
    let values: Vec<u32> = s.chars().map(transliterate).collect();
    t.note("vin.R8", || {
        "a letter counts as the value from 1 to 9 the rule gives it".to_owned()
    });
    let sum = weighted(t, "vin.R7", 1.., &values, &WEIGHTS);
    let r = remainder(t, "vin.R7", sum, 11);
    char::from_digit(r, 10).unwrap_or_else(|| {
        t.note("vin.R7", || "10 is written X".to_owned());
        'X'
    })
}

fn holds(s: &str, mode: Mode, t: &mut impl Trace) -> bool {
    let model_year = s.chars().nth(9).is_some_and(|c| MODEL_YEARS.contains(c));
    let model_year_ok = t.rule("vin.R4", "position 10 is a model year code", model_year);
    if mode == Mode::Permissive {
        return model_year_ok;
    }
    let expected = check_char(s, t);
    let ok = s.chars().nth(8) == Some(expected);
    t.digit("vin.R6", [9], [expected], ok) && model_year_ok
}

/// The steps of `isValid` in strict mode, the only one that checks the digit (`vin.R9`), for
/// `brasili explain`.
pub(crate) fn explain(value: &str, t: &mut Recorder) -> Outcome {
    let s = canonical("vin.explain", value)?;
    let ok = holds(&s, Mode::Strict, t);
    Ok((s, ok))
}

/// Whether `value` is a VIN in permissive mode (`vin.R1`-`vin.R5`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    is_valid_with(value, IsValidOptions::default())
}

/// [`is_valid`] with options. Strict mode also checks the 9th position (`vin.R6`).
#[must_use]
pub fn is_valid_with(value: &str, options: IsValidOptions) -> bool {
    canonical("vin.isValid", value).is_ok_and(|s| holds(&s, options.mode, &mut ()))
}

#[cfg(test)]
mod tests {
    use super::*;

    const STRICT: IsValidOptions = IsValidOptions { mode: Mode::Strict };

    #[test]
    fn strict_mode_checks_the_ninth_position() {
        assert!(is_valid("SGZCZ43D13S812715"));
        assert!(!is_valid_with("SGZCZ43D13S812715", STRICT));
        assert!(is_valid_with("5GZCZ43D13S812715", STRICT));
    }

    #[test]
    fn model_year_codes_leave_out_u_z_and_zero() {
        for c in ['U', 'Z', '0'] {
            let vin = format!("1M8GDM9AX{c}P042788");
            assert!(!is_valid(&vin), "{vin}");
        }
        assert!(is_valid("1M8GDM9AXKP042788"));
    }

    #[test]
    fn rejects_wrong_length_and_letters_outside_the_alphabet() {
        for vin in [
            "1M8GDM9AXKP04278",
            "1M8GDM9AXKP0427880",
            "1M8GDM9AIKP042788",
        ] {
            assert!(!is_valid(vin), "{vin}");
        }
    }

    #[test]
    fn spaces_and_case_do_not_matter() {
        assert!(is_valid_with("1m8gdm9axkp042788", STRICT));
        assert!(is_valid_with("1M8GDM9A XKP042788", STRICT));
    }
}
