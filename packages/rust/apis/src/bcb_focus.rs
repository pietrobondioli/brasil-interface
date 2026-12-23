//! Banco Central Focus: the annual market expectations of one indicator (`bcbFocus.R1`-`bcbFocus.R8`).

use std::fmt::Write as _;

use serde::Deserialize;
use serde_json::value::RawValue;

use crate::http::Client;
use crate::{ApiError, ApiErrorKind, ClientOptions, calendar, text};

const FUNCTION: &str = "bcbFocus.getExpectations";
const BASE_URL: &str = "https://olinda.bcb.gov.br";
const ISO: &str = "yyyy-mm-dd";

/// One annual row of a Focus survey (`bcbFocus.R3`). The decimals are strings, as the API writes
/// them.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Expectation {
    /// The indicator, as the reply names it.
    pub indicator: String,
    /// The detail of the indicator, or none.
    pub detail: Option<String>,
    /// The ISO date of the survey.
    pub survey_date: String,
    /// The year the expectation is for.
    pub reference_year: String,
    /// The mean, a decimal string.
    pub mean: String,
    /// The median, a decimal string.
    pub median: String,
    /// The standard deviation, a decimal string.
    pub standard_deviation: String,
    /// The lowest expectation, a decimal string, or none.
    pub min: Option<String>,
    /// The highest expectation, a decimal string, or none.
    pub max: Option<String>,
    /// The number of respondents, or none.
    pub respondents: Option<i64>,
    /// The size of the calculation base.
    pub base_count: i64,
}

/// The `value` list of a reply (`bcbFocus.R3`).
#[derive(Deserialize)]
struct Reply {
    value: Vec<RawRow>,
}

/// One row as the service writes it. Every key must be there, and each field is read by
/// [`expectation`], because `null` is allowed only where the rule says so.
#[derive(Deserialize)]
struct RawRow {
    #[serde(rename = "Indicador")]
    indicator: String,
    #[serde(rename = "IndicadorDetalhe")]
    detail: Box<RawValue>,
    #[serde(rename = "Data")]
    date: String,
    #[serde(rename = "DataReferencia")]
    reference_year: String,
    #[serde(rename = "Media")]
    mean: Box<RawValue>,
    #[serde(rename = "Mediana")]
    median: Box<RawValue>,
    #[serde(rename = "DesvioPadrao")]
    standard_deviation: Box<RawValue>,
    #[serde(rename = "Minimo")]
    min: Box<RawValue>,
    #[serde(rename = "Maximo")]
    max: Box<RawValue>,
    #[serde(rename = "numeroRespondentes")]
    respondents: Box<RawValue>,
    #[serde(rename = "baseCalculo")]
    base_count: Box<RawValue>,
}

/// The indicator after the trim (`bcbFocus.R1`): at most 256 code points, and not empty.
fn indicator_of(value: &str) -> Result<&str, ApiError> {
    let refused =
        |kind, message| ApiError::refused(kind, FUNCTION, "indicator", "bcbFocus.R1", message);
    if !text::within_cap(value) {
        let message = "indicator has more than 256 code points";
        return Err(ApiError::refused(
            ApiErrorKind::InvalidArgument,
            FUNCTION,
            "indicator",
            "C-NORM-8",
            message,
        ));
    }
    let trimmed = value.trim();
    if trimmed.is_empty() {
        return Err(refused(ApiErrorKind::InvalidArgument, "indicator is empty"));
    }
    Ok(trimmed)
}

/// The `OData` string literal of `value` (`bcbFocus.R2`): each quote doubled, then every byte that is
/// not an unreserved character of `RFC 3986` written as `%XX`.
fn literal_of(value: &str) -> String {
    let mut out = String::new();
    for byte in value.replace('\'', "''").bytes() {
        if byte.is_ascii_alphanumeric() || matches!(byte, b'-' | b'.' | b'_' | b'~') {
            out.push(char::from(byte));
        } else {
            // Writing to a String cannot fail.
            let _ = write!(out, "%{byte:02X}");
        }
    }
    out
}

/// One row of the reply (`bcbFocus.R3`). A survey date that does not exist is `upstream`.
fn expectation(client: &Client, row: RawRow) -> Result<Expectation, ApiError> {
    if calendar::parse(ISO, &row.date).is_none() {
        return Err(client.error(ApiErrorKind::Upstream, "a row has no survey date"));
    }
    Ok(Expectation {
        indicator: row.indicator,
        detail: text::optional_text(client, &row.detail)?,
        survey_date: row.date,
        reference_year: row.reference_year,
        mean: text::decimal(client, &row.mean)?,
        median: text::decimal(client, &row.median)?,
        standard_deviation: text::decimal(client, &row.standard_deviation)?,
        min: text::optional_decimal(client, &row.min)?,
        max: text::optional_decimal(client, &row.max)?,
        respondents: text::optional_whole(client, &row.respondents)?,
        base_count: text::whole(client, &row.base_count)?,
    })
}

/// Every annual row of `indicator`, newest survey first (`bcbFocus.R4`). An indicator with no rows,
/// or one the service does not know, gives an empty list (`bcbFocus.R5`).
///
/// # Errors
///
/// `InvalidInput` for an indicator over 256 code points and `InvalidArgument` for an empty one,
/// both before any request. Else the kinds of C-ERR-2.
pub fn get_expectations(indicator: &str) -> Result<Vec<Expectation>, ApiError> {
    get_expectations_with(indicator, ClientOptions::default())
}

/// [`get_expectations`] with options.
///
/// # Errors
///
/// As [`get_expectations`], and `InvalidArgument` for a bad option. The options are checked first.
pub fn get_expectations_with(
    indicator: &str,
    options: ClientOptions,
) -> Result<Vec<Expectation>, ApiError> {
    let client = Client::new(FUNCTION, BASE_URL, options)?;
    let name = indicator_of(indicator)?;
    let path = format!(
        "/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais?$filter=Indicador%20eq%20%27{}%27&$orderby=Data%20desc,DataReferencia%20desc&$format=json",
        literal_of(name)
    );
    let body = client.get_body_or_404(&path, None, "bcbFocus.R6")?;
    let reply: Reply = client.read(&body)?;
    reply
        .value
        .into_iter()
        .map(|row| expectation(&client, row))
        .collect()
}

#[cfg(test)]
mod tests {
    use serde_json::{Value, from_str, json};

    use super::*;

    #[test]
    fn indicator_is_trimmed_and_not_empty() {
        assert_eq!(indicator_of("  IPCA ").unwrap(), "IPCA");
        for blank in ["", "  \u{85}\u{3000} "] {
            assert_eq!(
                indicator_of(blank).unwrap_err().kind,
                ApiErrorKind::InvalidArgument
            );
        }
        let long = format!("{}x", " ".repeat(256));
        assert_eq!(
            indicator_of(&long).unwrap_err().kind,
            ApiErrorKind::InvalidArgument
        );
    }

    #[test]
    fn literal_doubles_quotes_and_encodes_the_rest() {
        assert_eq!(literal_of("IPCA'X \u{e9}"), "IPCA%27%27X%20%C3%A9");
        assert_eq!(literal_of("A-._~"), "A-._~");
    }

    #[test]
    fn a_row_with_one_bad_field_is_upstream() {
        let client = Client::new(FUNCTION, BASE_URL, ClientOptions::default()).unwrap();
        let good = json!({
            "Indicador": "IPCA", "IndicadorDetalhe": null, "Data": "2026-12-18",
            "DataReferencia": "2030", "Media": 13.5, "Mediana": 13,
            "DesvioPadrao": 0.5804, "Minimo": 3, "Maximo": 6.78,
            "numeroRespondentes": 118, "baseCalculo": 0
        });
        let row = |value: &Value| -> RawRow { from_str(&value.to_string()).unwrap() };
        assert!(expectation(&client, row(&good)).is_ok());
        let bad_fields = [
            ("Data", json!("2026-02-30")),
            ("IndicadorDetalhe", json!(5)),
            ("Media", json!(1e-7)),
            ("Mediana", json!("1")),
            ("DesvioPadrao", json!(1e-7)),
            ("Minimo", json!("3")),
            ("Maximo", json!(1e-7)),
            ("numeroRespondentes", json!(1.5)),
            ("baseCalculo", json!("0")),
        ];
        for (field, bad) in bad_fields {
            let mut value = good.clone();
            value[field] = bad;
            let error = expectation(&client, row(&value)).unwrap_err();
            assert_eq!(error.kind, ApiErrorKind::Upstream, "{field}");
        }
    }
}
