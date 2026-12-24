//! The records of `BrasilAPI` replies, and the serde readers of their fields (`brasilApi.R4`-`brasilApi.R20`).

use serde::{Deserialize, Deserializer};
use serde_json::value::RawValue;

use crate::text::{is_decimal, short_decimal};

/// A field the reply sends as a value or as null (`optional<...>`). Unlike `Option`'s own rule, a
/// missing field is an error, so it is `upstream` (C-ERR-2).
fn nullable<'de, T, D>(deserializer: D) -> Result<Option<T>, D::Error>
where
    T: Deserialize<'de>,
    D: Deserializer<'de>,
{
    Option::deserialize(deserializer)
}

/// The largest whole number JSON readers agree on, 2^53 - 1.
const MAX_SAFE: i64 = (1 << 53) - 1;

/// A whole number from -(2^53 - 1) to 2^53 - 1, or null. A bigger one is a body outside the shape
/// (`upstream`), as in the other clients.
fn nullable_safe<'de, D>(deserializer: D) -> Result<Option<i64>, D::Error>
where
    D: Deserializer<'de>,
{
    match nullable::<i64, D>(deserializer)? {
        Some(n) if !(-MAX_SAFE..=MAX_SAFE).contains(&n) => {
            Err(serde::de::Error::custom("the number is outside 2^53 - 1"))
        }
        value => Ok(value),
    }
}

/// A JSON number in its short decimal form, with no exponent (`brasilApi.R18`): `13.75` gives
/// `"13.75"`, and `10.0` gives `"10"`. The raw text is read, so an object or a string is not a number
/// and is a body outside the shape (`upstream`), an exponent is too.
fn decimal<'de, D: Deserializer<'de>>(deserializer: D) -> Result<String, D::Error> {
    Box::<RawValue>::deserialize(deserializer).and_then(|raw| {
        if !is_decimal(raw.get()) {
            return Err(serde::de::Error::custom(
                "the value is not a decimal without an exponent",
            ));
        }
        Ok(short_decimal(raw.get()))
    })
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
    #[serde(deserialize_with = "nullable_safe")]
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
    #[serde(deserialize_with = "nullable_safe")]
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
    #[serde(deserialize_with = "nullable_safe")]
    pub min: Option<i64>,
    /// The highest temperature, or `None`.
    #[serde(deserialize_with = "nullable_safe")]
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
        let rate = |json: &str| serde_json::from_str::<Rate>(json).map(|r| r.value);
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
        // The reply's own object with the key a number used to be wrapped in (brasilApi.R18).
        assert!(rate(r#"{"nome":"a","valor":{"\u0001":"13.75"}}"#).is_err());
    }

    #[test]
    fn a_cnpj_zip_code_is_eight_digits() {
        let company = |cep: &str| {
            let json = format!(
                r#"{{"cnpj":"00344163000191","razao_social":"r","nome_fantasia":"","descricao_situacao_cadastral":"ATIVA","data_inicio_atividade":null,"municipio":"m","uf":"DF","cep":{cep}}}"#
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
    fn a_whole_number_past_2_to_the_53_is_a_body_outside_the_shape() {
        let bank = |code: &str| {
            serde_json::from_str::<Bank>(&format!(
                r#"{{"ispb":"1","name":"n","code":{code},"fullName":"f"}}"#
            ))
        };
        assert_eq!(
            bank("9007199254740991").unwrap().code,
            Some(9_007_199_254_740_991)
        );
        assert!(bank("9007199254740992").is_err());
        assert!(bank("-9007199254740992").is_err());
        assert!(bank("\"x\"").is_err());

        let isbn = |year: &str| {
            serde_json::from_str::<IsbnBook>(&format!(
                r#"{{"isbn":"9780306406157","title":"t","subtitle":null,"authors":[],"publisher":null,"year":{year}}}"#
            ))
        };
        assert!(isbn("9007199254740992").is_err());

        let day = |min: &str| {
            serde_json::from_str::<CptecDay>(&format!(
                r#"{{"data":"2026-01-01","condicao_desc":"c","min":{min},"max":1}}"#
            ))
        };
        assert_eq!(
            day("-9007199254740991").unwrap().min,
            Some(-9_007_199_254_740_991)
        );
        assert!(day("9007199254740992").is_err());
    }
}
