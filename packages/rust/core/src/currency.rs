//! Amounts in reais (`currency.R1`-`currency.R19`).
//!
//! An amount is a decimal string with a point and at most two decimals.
//!
//! ```
//! use brasil_interface::currency;
//! assert_eq!(currency::format("1234.5").unwrap(), "R$ 1.234,50");
//! assert_eq!(currency::convert_to_words("1200.01").unwrap(), "mil e duzentos reais e um centavo");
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
/// One of each class of three digits, and what follows the words of any other count.
const CLASSES: [(&str, &str); 4] = [
    ("um bilhão", " bilhões"),
    ("um milhão", " milhões"),
    ("mil", " mil"),
    ("um", ""),
];
/// The integer part stays below one trillion (`currency.R16`).
const MAX_DIGITS: usize = 12;

/// How 14 is written (`currency.R13`).
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub enum Fourteen {
    /// `quatorze`.
    #[default]
    Quatorze,
    /// `catorze`.
    Catorze,
}

/// Options for [`convert_to_words_with`]. The default is [`Fourteen::Quatorze`].
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct ConvertToWordsOptions {
    /// How 14 is written.
    pub fourteen: Fourteen,
}

/// The whole reais with no leading zeros, and two digits of centavos (`currency.R1`, `R2`, `R19`).
fn amount(function: &'static str, value: &str) -> Result<(String, String), Error> {
    let text = bounded(value).unwrap_or_default();
    let (whole, cents) = text.split_once('.').unwrap_or((text, "0"));
    let shape_ok = !whole.is_empty() && matches!(cents.len(), 1 | 2);
    if !(shape_ok && all_digits(whole) && all_digits(cents)) {
        return Err(invalid_input(function, "currency.R1"));
    }
    let whole = whole.trim_start_matches('0');
    let whole = if whole.is_empty() { "0" } else { whole };
    Ok((whole.to_owned(), format!("{cents:0<2}")))
}

/// The word at `i` of a table, or nothing past its end.
fn word(table: &[&'static str], i: usize) -> &'static str {
    table.get(i).copied().unwrap_or_default()
}

/// 1 to 999 in words (`currency.R9`, `R11`, `R13`).
fn small_words(n: usize, fourteen: Fourteen) -> String {
    if n == 100 {
        return "cem".to_owned();
    }
    let rest = n % 100;
    let (tens, units) = match rest {
        14 if fourteen == Fourteen::Catorze => ("", "catorze"),
        0..=19 => ("", word(&UNITS, rest)),
        _ => (word(&TENS, rest / 10), word(&UNITS, rest % 10)),
    };
    join(" e ", &[word(&HUNDREDS, n / 100), tens, units])
}

/// The parts that are not empty, joined.
fn join(joiner: &str, parts: &[&str]) -> String {
    let full: Vec<&str> = parts.iter().copied().filter(|p| !p.is_empty()).collect();
    full.join(joiner)
}

/// A whole number of reais in words, from 1 (`currency.R9`-`R13`). `whole` has at most 12 digits.
fn whole_words(whole: &str, fourteen: Fourteen) -> String {
    let mut rest = format!("{whole:0>MAX_DIGITS$}");
    let exact_millions = rest.ends_with("000000");
    let mut words = String::new();
    for (one, many) in CLASSES {
        let tail = rest.split_off(3);
        let n: usize = rest.parse().unwrap_or_default();
        let is_last = tail.bytes().all(|b| b == b'0');
        rest = tail;
        if n == 0 {
            continue;
        }
        let part = if n == 1 {
            one.to_owned()
        } else {
            small_words(n, fourteen) + many
        };
        // Only the last class takes "e", and only below 100 or in whole hundreds (R11).
        let joiner = if is_last && (n < 100 || n.is_multiple_of(100)) {
            " e "
        } else {
            " "
        };
        words = join(joiner, &[&words, &part]);
    }
    if exact_millions {
        words.push_str(" de");
    }
    words
}

/// The amount as `R$ 1.234,56` (`currency.R3`, `R4`).
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is not an amount.
pub fn format(value: &str) -> Result<String, Error> {
    let (whole, cents) = amount("currency.format", value)?;
    let mut grouped = String::new();
    for (i, c) in whole.chars().enumerate() {
        if i > 0 && (whole.len() - i).is_multiple_of(3) {
            grouped.push('.');
        }
        grouped.push(c);
    }
    Ok(format!("R$ {grouped},{cents}"))
}

/// The amount in words, in lower case (`currency.R6`-`R18`).
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is not an amount; [`ErrorKind::OutOfRange`](crate::ErrorKind::OutOfRange) from one trillion.
pub fn convert_to_words(value: &str) -> Result<String, Error> {
    convert_to_words_with(value, ConvertToWordsOptions::default())
}

/// [`convert_to_words`] with options.
///
/// # Errors
///
/// As [`convert_to_words`].
pub fn convert_to_words_with(value: &str, options: ConvertToWordsOptions) -> Result<String, Error> {
    const FUNCTION: &str = "currency.convertToWords";
    let (whole, cents) = amount(FUNCTION, value)?;
    if whole.len() > MAX_DIGITS {
        return Err(out_of_range(
            FUNCTION,
            "currency.R16",
            "value is one trillion or more",
        ));
    }
    let reais = match whole.as_str() {
        "0" => String::new(),
        "1" => "um real".to_owned(),
        _ => whole_words(&whole, options.fourteen) + " reais",
    };
    let centavos = match cents.as_str() {
        "00" => String::new(),
        "01" => "um centavo".to_owned(),
        _ => small_words(cents.parse().unwrap_or_default(), options.fourteen) + " centavos",
    };
    let words = join(" e ", &[&reais, &centavos]);
    Ok(if words.is_empty() {
        "zero reais".to_owned()
    } else {
        words
    })
}

/// The canonical form of a display amount: `R$ 1.234,56` is `1234.56` (`currency.R20`-`R23`).
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) for any other text, a sign, misplaced
/// thousands dots, or a value over 256 code points.
pub fn parse(value: &str) -> Result<String, Error> {
    const FUNCTION: &str = "currency.parse";
    let Some(s) = bounded(value) else {
        return Err(invalid_input(FUNCTION, "currency.R23"));
    };
    if s.contains('-') {
        return Err(invalid_input(FUNCTION, "currency.R23"));
    }
    let body = s.strip_prefix("R$ ").unwrap_or(s);
    let Some((int, cents)) = body.rsplit_once(',') else {
        return Err(invalid_input(FUNCTION, "currency.R20"));
    };
    let digits_and_dots = !int.is_empty() && int.bytes().all(|b| b.is_ascii_digit() || b == b'.');
    if !digits_and_dots || cents.len() != 2 || !all_digits(cents) {
        return Err(invalid_input(FUNCTION, "currency.R20"));
    }
    if !grouped(int) {
        return Err(invalid_input(FUNCTION, "currency.R21"));
    }
    let whole = int.replace('.', "");
    let whole = whole.trim_start_matches('0');
    let whole = if whole.is_empty() { "0" } else { whole };
    Ok(format!("{whole}.{cents}"))
}

/// Whether the thousands dots of an integer part group its digits in threes (`currency.R21`).
fn grouped(int: &str) -> bool {
    let groups: Vec<&str> = int.split('.').collect();
    groups.len() == 1
        || groups.iter().enumerate().all(|(i, g)| {
            all_digits(g)
                && if i == 0 {
                    (1..=3).contains(&g.len())
                } else {
                    g.len() == 3
                }
        })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn catorze_replaces_quatorze_in_every_class() {
        let options = ConvertToWordsOptions {
            fourteen: Fourteen::Catorze,
        };
        assert_eq!(
            convert_to_words_with("14014.14", options).unwrap(),
            "catorze mil e catorze reais e catorze centavos"
        );
        assert_eq!(convert_to_words("114").unwrap(), "cento e quatorze reais");
    }

    #[test]
    fn parse_takes_the_display_form_back() {
        assert_eq!(parse("R$ 1.234,56").unwrap(), "1234.56");
        assert_eq!(parse("0.100,00").unwrap(), "100.00");
        assert_eq!(parse("0,50").unwrap(), "0.50");
        assert_eq!(parse("1.23,45").unwrap_err().rule, "currency.R21");
        assert_eq!(parse(",50").unwrap_err().rule, "currency.R20");
        assert_eq!(parse("-1,00").unwrap_err().rule, "currency.R23");
    }

    #[test]
    fn format_has_no_upper_limit() {
        assert_eq!(format(&"1".repeat(13)).unwrap(), "R$ 1.111.111.111.111,00");
        assert_eq!(
            convert_to_words(&"1".repeat(13)).unwrap_err().kind.as_str(),
            "out_of_range"
        );
        assert_eq!(
            format(&"1".repeat(257)).unwrap_err().kind.as_str(),
            "invalid_input"
        );
    }
}
