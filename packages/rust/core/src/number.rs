//! Whole numbers in words (`number.R1`-`number.R11`).
//!
//! ```
//! use brasil_interface::number;
//! assert_eq!(number::convert_to_words("1205").unwrap(), "mil duzentos e cinco");
//! ```

use crate::Error;
use crate::error::{invalid_input, out_of_range};
use crate::norm::{all_digits, bounded};

const UNITS: [&str; 20] = [
    "",
    "um",
    "dois",
    "três",
    "quatro",
    "cinco",
    "seis",
    "sete",
    "oito",
    "nove",
    "dez",
    "onze",
    "doze",
    "treze",
    "quatorze",
    "quinze",
    "dezesseis",
    "dezessete",
    "dezoito",
    "dezenove",
];
const TENS: [&str; 10] = [
    "",
    "",
    "vinte",
    "trinta",
    "quarenta",
    "cinquenta",
    "sessenta",
    "setenta",
    "oitenta",
    "noventa",
];
const HUNDREDS: [&str; 10] = [
    "",
    "cento",
    "duzentos",
    "trezentos",
    "quatrocentos",
    "quinhentos",
    "seiscentos",
    "setecentos",
    "oitocentos",
    "novecentos",
];
const HUNDREDS_FEMININE: [&str; 10] = [
    "",
    "cento",
    "duzentas",
    "trezentas",
    "quatrocentas",
    "quinhentas",
    "seiscentas",
    "setecentas",
    "oitocentas",
    "novecentas",
];
/// The classes from the largest: each power of ten, its scale words for 1 and for the other counts
/// (`number.R4`, `R7`). The units have none.
const CLASSES: [(u64, &str, &str); 4] = [
    (1_000_000_000, "um bilhão", " bilhões"),
    (1_000_000, "um milhão", " milhões"),
    (1_000, "mil", " mil"),
    (1, "", ""),
];
/// The value stays below one trillion (`number.R10`).
const MAX_DIGITS: usize = 12;

/// The gender of the units and the mil class (`number.R8`).
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub enum Gender {
    /// `um`, `dois`, `duzentos`.
    #[default]
    Masculine,
    /// `uma`, `duas`, `duzentas`.
    Feminine,
}

/// How 14 is written (`number.R9`).
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub enum Fourteen {
    /// `quatorze`.
    #[default]
    Quatorze,
    /// `catorze`.
    Catorze,
}

/// Options for [`convert_to_words_with`]. The defaults are masculine and [`Fourteen::Quatorze`].
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct ConvertToWordsOptions {
    /// The gender (`number.R8`).
    pub gender: Gender,
    /// How 14 is written (`number.R9`).
    pub fourteen: Fourteen,
}

/// The word at `i` of a table, or nothing past its end.
fn word(table: &[&'static str], i: u64) -> &'static str {
    usize::try_from(i)
        .ok()
        .and_then(|i| table.get(i))
        .copied()
        .unwrap_or_default()
}

/// One word for 1 to 19 (`number.R5`, `R8`, `R9`).
fn unit(n: u64, gender: Gender, fourteen: Fourteen) -> &'static str {
    match (n, gender, fourteen) {
        (14, _, Fourteen::Catorze) => "catorze",
        (1, Gender::Feminine, _) => "uma",
        (2, Gender::Feminine, _) => "duas",
        _ => word(&UNITS, n),
    }
}

/// The parts that are not empty, joined.
fn join(joiner: &str, parts: &[&str]) -> String {
    let full: Vec<&str> = parts.iter().copied().filter(|p| !p.is_empty()).collect();
    full.join(joiner)
}

/// A class of value 1 to 999 in words (`number.R5`).
fn class_words(value: u64, gender: Gender, fourteen: Fourteen) -> String {
    if value == 100 {
        return "cem".to_owned();
    }
    let hundreds = match gender {
        Gender::Masculine => HUNDREDS,
        Gender::Feminine => HUNDREDS_FEMININE,
    };
    let rest = value % 100;
    let tail = if rest >= 20 {
        join(
            " e ",
            &[word(&TENS, rest / 10), unit(rest % 10, gender, fourteen)],
        )
    } else {
        unit(rest, gender, fourteen).to_owned()
    };
    join(" e ", &[word(&hundreds, value / 100), &tail])
}

/// The value of up to 12 ASCII digits. The caller checks the digits, so there is no error to return.
pub(crate) fn digits_value(digits: &str) -> u64 {
    digits.bytes().fold(0, |n, d| n * 10 + u64::from(d - b'0'))
}

/// The words of a whole number from 1 to 10^12 - 1, with the default options.
pub(crate) fn words(n: u64) -> String {
    words_of(n, ConvertToWordsOptions::default())
}

/// The words of a whole number from 1 to 10^12 - 1, with the joins of `number.R6`.
fn words_of(n: u64, options: ConvertToWordsOptions) -> String {
    let mut parts: Vec<(u64, String)> = Vec::new();
    for (power, one, plural) in CLASSES {
        let value = (n / power) % 1000;
        if value > 0 {
            let gender = if power <= 1_000 {
                options.gender
            } else {
                Gender::Masculine
            };
            let text = match (power, value) {
                (1, _) => class_words(value, gender, options.fourteen),
                (_, 1) => one.to_owned(),
                _ => format!("{}{plural}", class_words(value, gender, options.fourteen)),
            };
            parts.push((value, text));
        }
    }
    let last = parts.len().saturating_sub(1);
    let mut words = String::new();
    for (k, (value, text)) in parts.iter().enumerate() {
        if k > 0 {
            let joiner = if k == last && (*value < 100 || value % 100 == 0) {
                " e "
            } else {
                " "
            };
            words.push_str(joiner);
        }
        words.push_str(text);
    }
    words
}

/// The whole number in words, in lower case, with the default options (`number.R1`-`R11`).
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is not digits;
/// [`ErrorKind::OutOfRange`](crate::ErrorKind::OutOfRange) from one trillion.
pub fn convert_to_words(value: &str) -> Result<String, Error> {
    convert_to_words_with(value, ConvertToWordsOptions::default())
}

/// [`convert_to_words`] with options.
///
/// # Errors
///
/// As [`convert_to_words`].
pub fn convert_to_words_with(value: &str, options: ConvertToWordsOptions) -> Result<String, Error> {
    const FUNCTION: &str = "number.convertToWords";
    let Some(trimmed) = bounded(value) else {
        return Err(invalid_input(FUNCTION, "number.R2"));
    };
    if trimmed.is_empty() || !all_digits(trimmed) {
        return Err(invalid_input(FUNCTION, "number.R1"));
    }
    let digits = trimmed.trim_start_matches('0');
    if digits.len() > MAX_DIGITS {
        return Err(out_of_range(
            FUNCTION,
            "number.R10",
            "value is ten to the twelfth or more",
        ));
    }
    if digits.is_empty() {
        return Ok("zero".to_owned());
    }
    Ok(words_of(digits_value(digits), options))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_value_past_u32_is_spelled_out() {
        assert_eq!(convert_to_words("5000000000").unwrap(), "cinco bilhões");
        assert_eq!(
            convert_to_words("4294967296").unwrap(),
            "quatro bilhões duzentos e noventa e quatro milhões novecentos e sessenta e sete mil duzentos e noventa e seis"
        );
    }

    #[test]
    fn feminine_and_catorze_reach_each_class() {
        let options = ConvertToWordsOptions {
            gender: Gender::Feminine,
            fourteen: Fourteen::Catorze,
        };
        assert_eq!(words_of(2_000, options), "duas mil");
        assert_eq!(words_of(1_014, options), "mil e catorze");
        assert_eq!(words_of(2_000_000, options), "dois milhões");
    }
}
