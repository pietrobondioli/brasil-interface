//! The records of `BrasilAPI` replies, and the serde readers of their fields (`brasilApi.R4`-`brasilApi.R20`).

use serde::{Deserialize, Deserializer};

/// A field the reply sends as a value or as null (`optional<...>`). Unlike `Option`'s own rule, a
/// missing field is an error, so it is `upstream` (C-ERR-2).
fn nullable<'de, T, D>(deserializer: D) -> Result<Option<T>, D::Error>
where
    T: Deserialize<'de>,
    D: Deserializer<'de>,
{
    Option::deserialize(deserializer)
}

/// A number as its text: `numbers_as_text` writes each JSON number as an object with this key.
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct NumberText {
    #[serde(rename = "\u{1}")]
    text: String,
}

/// A JSON number in its short decimal form, with no exponent (`brasilApi.R18`): `13.75` gives
/// `"13.75"`, and `10.0` gives `"10"`. An exponent, or a value that is not a number, is a body outside
/// the shape (`upstream`).
fn decimal<'de, D: Deserializer<'de>>(deserializer: D) -> Result<String, D::Error> {
    let NumberText { text } = NumberText::deserialize(deserializer)?;
    if !is_short_decimal(&text) {
        return Err(serde::de::Error::custom(
            "the value is not a decimal without an exponent",
        ));
    }
    Ok(if text.contains('.') {
        text.trim_end_matches('0').trim_end_matches('.').to_owned()
    } else {
        text
    })
}

/// An optional minus sign, digits, and an optional fraction of digits: a JSON number with no exponent.
fn is_short_decimal(text: &str) -> bool {
    let digits = text.strip_prefix('-').unwrap_or(text);
    let (whole, fraction) = match digits.split_once('.') {
        Some((whole, fraction)) => (whole, Some(fraction)),
        None => (digits, None),
    };
    let all_digits = |s: &str| !s.is_empty() && s.bytes().all(|b| b.is_ascii_digit());
    all_digits(whole) && fraction.is_none_or(all_digits)
}

/// The body with each JSON number written as `{"\u0001": "<its text>"}`, so serde reads the digits the
/// reply sends (`brasilApi.R18`). A string is copied whole, so a number inside one is not wrapped.
pub(super) fn numbers_as_text(body: &str) -> String {
    let mut out = String::with_capacity(body.len() + 16);
    let mut rest = body;
    while let Some(c) = rest.chars().next() {
        let end = if c == '"' {
            string_end(rest)
        } else {
            token_end(rest, c)
        };
        let token = &rest[..end];
        if matches!(c, '-' | '0'..='9') {
            out.push_str("{\"\\u0001\":\"");
            out.push_str(token);
            out.push_str("\"}");
        } else {
            out.push_str(token);
        }
        rest = &rest[end..];
    }
    out
}

/// The byte after the closing quote of the string that `text` starts with, or the end of `text`.
fn string_end(text: &str) -> usize {
    let mut escaped = false;
    let close = text.bytes().skip(1).position(|b| {
        let closes = !escaped && b == b'"';
        escaped = !escaped && b == b'\\';
        closes
    });
    close.map_or(text.len(), |i| i + 2)
}

/// The length of the run of number characters at the start of `text`, or of `first`, its one other character.
fn token_end(text: &str, first: char) -> usize {
    let number = text
        .bytes()
        .take_while(|b| matches!(b, b'-' | b'+' | b'.' | b'0'..=b'9' | b'e' | b'E'))
        .count();
    if number == 0 {
        first.len_utf8()
    } else {
        number
    }
}

/// The NCM code without its dots, which is eight digits (`brasilApi.R14`).
fn without_dots<'de, D: Deserializer<'de>>(deserializer: D) -> Result<String, D::Error> {
    let code = String::deserialize(deserializer)?.replace('.', "");
    digits_of(&code, 8).map_err(serde::de::Error::custom)
}

/// The CEP, which is eight digits.
fn zip_code<'de, D: Deserializer<'de>>(deserializer: D) -> Result<String, D::Error> {
    let cep = String::deserialize(deserializer)?;
    digits_of(&cep, 8).map_err(serde::de::Error::custom)
}

/// The ISBN, which is 13 digits (`brasilApi.R12`).
fn isbn13<'de, D: Deserializer<'de>>(deserializer: D) -> Result<String, D::Error> {
    let isbn = String::deserialize(deserializer)?;
    digits_of(&isbn, 13).map_err(serde::de::Error::custom)
}

/// The text, if it is `count` ASCII digits; otherwise a body outside the shape (`upstream`).
fn digits_of(text: &str, count: usize) -> Result<String, &'static str> {
    if text.len() == count && text.bytes().all(|b| b.is_ascii_digit()) {
        Ok(text.to_owned())
    } else {
        Err("a code has the wrong number of digits")
    }
}

/// A bank or payment institution (`brasilApi.R5`).
#[derive(Debug, Clone, PartialEq, Eq, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct Bank {
    /// The ISPB, eight digits.
    pub ispb: String,
    /// The name.
    pub name: String,
    /// The COMPE code, or `None` for an institution that has none.
    #[serde(deserialize_with = "nullable")]
    pub code: Option<i64>,
    /// The full name.
    pub full_name: String,
}

/// The state and the cities of an area code (`brasilApi.R7`).
#[derive(Debug, Clone, PartialEq, Eq, Deserialize)]
pub struct DddInfo {
    /// The UF, such as `SP`.
    pub state: String,
    /// The city names, in the order of the reply.
    pub cities: Vec<String>,
}

/// A national holiday (`brasilApi.R9`).
#[derive(Debug, Clone, PartialEq, Eq, Deserialize)]
pub struct Holiday {
    /// The ISO date, `YYYY-MM-DD`.
    pub date: String,
    /// The name.
    pub name: String,
    /// The kind, such as `national`.
    #[serde(rename = "type")]
    pub category: String,
}

/// A car brand of the FIPE table (`brasilApi.R10`).
#[derive(Debug, Clone, PartialEq, Eq, Deserialize)]
pub struct FipeBrand {
    /// The FIPE brand code, as text.
    #[serde(rename = "valor")]
    pub code: String,
    /// The name.
    #[serde(rename = "nome")]
    pub name: String,
}

/// A company in the CNPJ register (`brasilApi.R4`).
#[derive(Debug, Clone, PartialEq, Eq, Deserialize)]
pub struct CnpjInfo {
    /// The 14 digits.
    pub cnpj: String,
    /// The legal name.
    #[serde(rename = "razao_social")]
    pub legal_name: String,
    /// The trade name, empty when there is none.
    #[serde(rename = "nome_fantasia")]
    pub trade_name: String,
    /// The registration status, such as `ATIVA`.
    #[serde(rename = "descricao_situacao_cadastral")]
    pub status: String,
    /// The ISO date the activity started, or `None`.
    #[serde(rename = "data_inicio_atividade", deserialize_with = "nullable")]
    pub opened_on: Option<String>,
    /// The city.
    #[serde(rename = "municipio")]
    pub city: String,
    /// The UF.
    pub uf: String,
    /// The CEP, eight digits.
    #[serde(rename = "cep", deserialize_with = "zip_code")]
    pub zip_code: String,
}

/// A book, by its ISBN-13 (`brasilApi.R12`).
#[derive(Debug, Clone, PartialEq, Eq, Deserialize)]
pub struct IsbnBook {
    /// The ISBN-13, 13 digits.
    #[serde(deserialize_with = "isbn13")]
    pub isbn: String,
    /// The title.
    pub title: String,
    /// The subtitle, or `None`.
    #[serde(deserialize_with = "nullable")]
    pub subtitle: Option<String>,
    /// The authors, in the order of the reply.
    pub authors: Vec<String>,
    /// The publisher, or `None`.
    #[serde(deserialize_with = "nullable")]
    pub publisher: Option<String>,
    /// The year, or `None`.
    #[serde(deserialize_with = "nullable")]
    pub year: Option<i64>,
}

/// An NCM code, with its validity (`brasilApi.R14`).
#[derive(Debug, Clone, PartialEq, Eq, Deserialize)]
pub struct NcmCode {
    /// The eight digits, without the dots.
    #[serde(rename = "codigo", deserialize_with = "without_dots")]
    pub code: String,
    /// The description, with the HTML markup the service sends.
    #[serde(rename = "descricao")]
    pub description: String,
    /// The ISO date the code starts.
    #[serde(rename = "data_inicio")]
    pub start_date: String,
    /// The ISO date the code ends, `9999-12-31` when it has no end.
    #[serde(rename = "data_fim")]
    pub end_date: String,
}

/// An institution that takes part in Pix (`brasilApi.R15`).
#[derive(Debug, Clone, PartialEq, Eq, Deserialize)]
pub struct PixParticipant {
    /// The ISPB, eight digits.
    pub ispb: String,
    /// The name.
    #[serde(rename = "nome")]
    pub name: String,
    /// The short name.
    #[serde(rename = "nome_reduzido")]
    pub short_name: String,
    /// The modality of taking part.
    #[serde(rename = "modalidade_participacao")]
    pub modality: String,
    /// The type of taking part.
    #[serde(rename = "tipo_participacao")]
    pub participation_type: String,
    /// The ISO date the operation started, or `None`.
    #[serde(rename = "inicio_operacao", deserialize_with = "nullable")]
    pub started_on: Option<String>,
}

/// Whether a `.br` domain is free to register (`brasilApi.R17`). It is not RDAP (DEC-66).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct DomainAvailability {
    /// The domain, in lower case.
    pub domain: String,
    /// `true` when the domain is free.
    pub available: bool,
}

/// A reference rate or index (`brasilApi.R18`).
#[derive(Debug, Clone, PartialEq, Eq, Deserialize)]
pub struct Rate {
    /// The name, such as `Selic`.
    #[serde(rename = "nome")]
    pub name: String,
    /// The rate as a decimal string, such as `13.75`.
    #[serde(rename = "valor", deserialize_with = "decimal")]
    pub value: String,
}

/// One day of a CPTEC forecast (`brasilApi.R20`).
#[derive(Debug, Clone, PartialEq, Eq, Deserialize)]
pub struct CptecDay {
    /// The ISO date.
    #[serde(rename = "data")]
    pub date: String,
    /// The condition, in words.
    #[serde(rename = "condicao_desc")]
    pub condition: String,
    /// The lowest temperature, or `None`.
    #[serde(deserialize_with = "nullable")]
    pub min: Option<i64>,
    /// The highest temperature, or `None`.
    #[serde(deserialize_with = "nullable")]
    pub max: Option<i64>,
}

/// The forecast of a CPTEC city (`brasilApi.R20`).
#[derive(Debug, Clone, PartialEq, Eq, Deserialize)]
pub struct CptecForecast {
    /// The city.
    #[serde(rename = "cidade")]
    pub city: String,
    /// The state, such as `SP`.
    #[serde(rename = "estado")]
    pub state: String,
    /// The ISO date the forecast was updated.
    #[serde(rename = "atualizado_em")]
    pub updated_on: String,
    /// The days, in the order of the reply.
    #[serde(rename = "clima")]
    pub days: Vec<CptecDay>,
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::brasil_api::{IsbnBook, NcmCode, Rate};

    #[test]
    fn a_rate_is_a_short_decimal_string() {
        let rate =
            |json: &str| serde_json::from_str::<Rate>(&numbers_as_text(json)).map(|r| r.value);
        assert_eq!(
            rate(r#"{"nome":"a","valor":13.75}"#).ok().as_deref(),
            Some("13.75")
        );
        assert_eq!(
            rate(r#"{"nome":"a","valor":13.50}"#).ok().as_deref(),
            Some("13.5")
        );
        assert_eq!(
            rate(r#"{"nome":"a","valor":10.0}"#).ok().as_deref(),
            Some("10")
        );
        assert_eq!(
            rate(r#"{"nome":"a","valor":10}"#).ok().as_deref(),
            Some("10")
        );
        assert_eq!(
            rate(r#"{"nome":"a","valor":-2}"#).ok().as_deref(),
            Some("-2")
        );
        assert_eq!(
            rate(r#"{"nome":"a","valor":0.0000001}"#).ok().as_deref(),
            Some("0.0000001")
        );
        assert!(rate(r#"{"nome":"a","valor":1e-07}"#).is_err());
        assert!(rate(r#"{"nome":"a","valor":1e-3}"#).is_err());
        assert!(rate(r#"{"nome":"a","valor":"13.75"}"#).is_err());
        assert!(rate(r#"{"nome":"a","valor":null}"#).is_err());
    }

    #[test]
    fn a_cnpj_zip_code_is_eight_digits() {
        let company = |cep: &str| {
            let json = format!(
                r#"{{"cnpj":"50926201000192","razao_social":"r","nome_fantasia":"","descricao_situacao_cadastral":"ATIVA","data_inicio_atividade":null,"municipio":"m","uf":"DF","cep":{cep}}}"#
            );
            serde_json::from_str::<CnpjInfo>(&json).map(|c| c.zip_code)
        };
        assert_eq!(company(r#""70040912""#).ok().as_deref(), Some("70040912"));
        assert!(company(r#""7004091""#).is_err());
        assert!(company(r#""7004-0912""#).is_err());
        assert!(company("70040912").is_err());
    }

    #[test]
    fn an_isbn_is_13_digits_and_an_ncm_code_8_digits() {
        let book = |isbn: &str| {
            serde_json::from_str::<IsbnBook>(&format!(
                    r#"{{"isbn":"{isbn}","title":"t","subtitle":null,"authors":[],"publisher":null,"year":null}}"#
                ))
                .is_ok()
        };
        assert!(book("9788535902778"));
        assert!(!book("978853590277"));
        assert!(!book("97885359027X8"));
        let ncm = |code: &str| {
            serde_json::from_str::<NcmCode>(&format!(
                    r#"{{"codigo":"{code}","descricao":"d","data_inicio":"2000-01-01","data_fim":"9999-12-31"}}"#
                ))
                .is_ok()
        };
        assert!(ncm("8471.30.12"));
        assert!(!ncm("8471.30.1"));
        assert!(serde_json::from_str::<IsbnBook>(
                r#"{"isbn":9788535902778,"title":"t","subtitle":null,"authors":[],"publisher":null,"year":null}"#
            )
            .is_err());
        assert!(serde_json::from_str::<NcmCode>(
                r#"{"codigo":84713012,"descricao":"d","data_inicio":"2000-01-01","data_fim":"9999-12-31"}"#
            )
            .is_err());
    }

    #[test]
    fn numbers_keep_their_text_and_strings_are_untouched() {
        assert_eq!(
            numbers_as_text(r#"{"a":"1e-3, 2","b":[1.50,-0]}"#),
            r#"{"a":"1e-3, 2","b":[{"\u0001":"1.50"},{"\u0001":"-0"}]}"#
        );
        assert_eq!(numbers_as_text(r#""x\"1""#), r#""x\"1""#);
    }
}
