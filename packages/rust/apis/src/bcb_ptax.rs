//! Banco Central PTAX: the closing rate of one currency on one day (`bcbPtax.R1`-`bcbPtax.R8`).

use serde::Deserialize;
use serde_json::value::RawValue;

use crate::http::Client;
use crate::{ApiError, ApiErrorKind, ClientOptions, calendar, text};

const FUNCTION: &str = "bcbPtax.getRate";
const BASE_URL: &str = "https://olinda.bcb.gov.br";
const ISO: &str = "yyyy-mm-dd";
/// The bulletin that closes the day (`bcbPtax.R4`).
const CLOSING: &str = "Fechamento PTAX";

/// The closing rate of one currency on one day (`bcbPtax.R4`).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct PtaxRate {
    /// The ISO date asked for.
    pub date: String,
    /// The currency code, trimmed and in upper case.
    pub currency: String,
    /// The buy rate, a decimal string.
    pub buy: String,
    /// The sell rate, a decimal string.
    pub sell: String,
}

/// The `value` list of a reply. Each row stays raw until it is read.
#[derive(Deserialize)]
struct Reply {
    value: Vec<Box<RawValue>>,
}

/// The bulletin and its time of one row (`bcbPtax.R4`).
#[derive(Deserialize)]
struct Bulletin {
    #[serde(rename = "tipoBoletim")]
    kind: String,
    #[serde(rename = "dataHoraCotacao")]
    time: String,
}

/// The two rates of the closing row.
#[derive(Deserialize)]
struct Quotes {
    #[serde(rename = "cotacaoCompra")]
    buy: Box<RawValue>,
    #[serde(rename = "cotacaoVenda")]
    sell: Box<RawValue>,
}

/// The currency code of `value` (`bcbPtax.R1`): at most 256 code points, and then, trimmed,
/// exactly three ASCII letters, in upper case.
fn currency_of(value: &str) -> Result<String, ApiError> {
    let refused =
        |kind, rule, message| ApiError::refused(kind, FUNCTION, "currency", rule, message);
    if !text::within_cap(value) {
        let message = "currency has more than 256 code points";
        return Err(refused(
            ApiErrorKind::InvalidArgument,
            "bcbPtax.R1",
            message,
        ));
    }
    let code = value.trim();
    if code.len() != 3 || !code.bytes().all(|b| b.is_ascii_alphabetic()) {
        let message = "currency must be three letters";
        return Err(refused(
            ApiErrorKind::InvalidArgument,
            "bcbPtax.R1",
            message,
        ));
    }
    Ok(code.to_ascii_uppercase())
}

/// The latest closing row of a reply (`bcbPtax.R4`), or none when it has none (`bcbPtax.R5`). The
/// time is compared as text, and the first of equal times wins. Every row's bulletin and time are
/// read, so a row without them is `upstream`.
fn closing_of<'a>(
    client: &Client,
    rows: &'a [Box<RawValue>],
) -> Result<Option<&'a RawValue>, ApiError> {
    let mut best: Option<(String, &'a RawValue)> = None;
    for row in rows {
        let bulletin: Bulletin = client.read(row.get())?;
        let later = best.as_ref().is_none_or(|(time, _)| bulletin.time > *time);
        if bulletin.kind == CLOSING && later {
            best = Some((bulletin.time, &**row));
        }
    }
    Ok(best.map(|(_, row)| row))
}

/// The closing PTAX rate of `currency` on `date` (an ISO date), or none when the day has no closing
/// bulletin (`bcbPtax.R5`): weekends, holidays, future dates and codes the BCB does not publish.
///
/// # Errors
///
/// `InvalidArgument` for a currency that is not three letters, and `InvalidInput` for a currency
/// over 256 code points or a date that does not exist; both before any request. Else the kinds of
/// C-ERR-2.
pub fn get_rate(currency: &str, date: &str) -> Result<Option<PtaxRate>, ApiError> {
    get_rate_with(currency, date, ClientOptions::default())
}

/// [`get_rate`] with options.
///
/// # Errors
///
/// As [`get_rate`], and `InvalidArgument` for a bad option. The options are checked first.
pub fn get_rate_with(
    currency: &str,
    date: &str,
    options: ClientOptions,
) -> Result<Option<PtaxRate>, ApiError> {
    let client = Client::new(FUNCTION, BASE_URL, options)?;
    let code = currency_of(currency)?;
    let day = calendar::parse(ISO, date).ok_or_else(|| {
        let message = "date is not an ISO date";
        ApiError::refused(
            ApiErrorKind::InvalidInput,
            FUNCTION,
            "date",
            "bcbPtax.R2",
            message,
        )
    })?;
    let (year, month, of_day) = calendar::civil(day);
    let path = format!(
        "/olinda/servico/PTAX/versao/v1/odata/CotacaoMoedaDia(moeda=@moeda,dataCotacao=@dataCotacao)?@moeda='{code}'&@dataCotacao='{month:02}-{of_day:02}-{year:04}'&$format=json"
    );
    let body = client.get_body_or_404(&path, None, "bcbPtax.R6")?;
    let reply: Reply = client.read(&body)?;
    let Some(row) = closing_of(&client, &reply.value)? else {
        return Ok(None);
    };
    let quotes: Quotes = client.read(row.get())?;
    Ok(Some(PtaxRate {
        date: date.to_owned(),
        currency: code,
        buy: text::decimal(&client, &quotes.buy)?,
        sell: text::decimal(&client, &quotes.sell)?,
    }))
}

#[cfg(test)]
mod tests {
    use serde_json::from_str;

    use super::*;

    fn rows(text: &str) -> Vec<Box<RawValue>> {
        from_str::<Reply>(text).unwrap().value
    }

    #[test]
    fn currency_is_three_letters_in_upper_case_after_the_trim() {
        assert_eq!(currency_of(" usd ").unwrap(), "USD");
        for bad in ["", "US", "US D", "U1D", "USDX", "\u{e9}AB"] {
            assert_eq!(
                currency_of(bad).unwrap_err().kind,
                ApiErrorKind::InvalidArgument,
                "{bad}"
            );
        }
        let long = format!("{}AB", " ".repeat(255));
        assert_eq!(
            currency_of(&long).unwrap_err().kind,
            ApiErrorKind::InvalidArgument
        );
    }

    #[test]
    fn the_latest_closing_row_wins_and_the_first_of_equal_times() {
        let body = r#"{"value":[
            {"tipoBoletim":"Fechamento PTAX","dataHoraCotacao":"2024-03-15 09:00","n":1},
            {"tipoBoletim":"Intermediario","dataHoraCotacao":"2024-03-15 18:00"},
            {"tipoBoletim":"Fechamento PTAX","dataHoraCotacao":"2024-03-15 13:00","n":2},
            {"tipoBoletim":"Fechamento PTAX","dataHoraCotacao":"2024-03-15 13:00","n":3}
        ]}"#;
        let client = Client::new(FUNCTION, BASE_URL, ClientOptions::default()).unwrap();
        let reply = rows(body);
        let row = closing_of(&client, &reply).unwrap().unwrap();
        assert!(row.get().contains("\"n\":2"));
        let none = rows(r#"{"value":[{"tipoBoletim":"Intermediario","dataHoraCotacao":"x"}]}"#);
        assert!(closing_of(&client, &none).unwrap().is_none());
    }
}
