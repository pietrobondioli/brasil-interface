//! Banco Central time series, SGS (`bcbSgs.R1`-`bcbSgs.R13`).

use serde::Deserialize;
use serde_json::Value;

use crate::http::Client;
use crate::text::is_decimal;
use crate::{ApiError, ApiErrorKind, ClientOptions, calendar};

const FUNCTION: &str = "bcbSgs.getSeries";
const SELIC_FUNCTION: &str = "bcbSgs.selic";
const IPCA_FUNCTION: &str = "bcbSgs.ipca";
const CDI_FUNCTION: &str = "bcbSgs.cdi";
const SELIC_CODE: i64 = 11;
const BASE_URL: &str = "https://api.bcb.gov.br";
const ISO: &str = "yyyy-mm-dd";
const BRAZILIAN: &str = "dd/mm/yyyy";
/// The largest whole number JSON readers agree on, 2^53 - 1 (`bcbSgs.R1`).
const MAX_CODE: i64 = (1 << 53) - 1;

/// One value of a series.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct SeriesPoint {
    /// The ISO date.
    pub date: String,
    /// The value, as the API writes it: a decimal string.
    pub value: String,
}

/// A value of a reply (`bcbSgs.R5`).
#[derive(Deserialize)]
struct RawPoint {
    data: String,
    valor: String,
}

/// Year, month and day in the form of `yyyy-mm-dd`.
fn iso((year, month, day): (i64, i64, i64)) -> String {
    format!("{year:04}-{month:02}-{day:02}")
}

/// `dd/MM/yyyy`, the form the API reads (`bcbSgs.R4`).
fn brazilian(n: i64) -> String {
    let (year, month, day) = calendar::civil(n);
    format!("{day:02}/{month:02}/{year:04}")
}

/// Consecutive windows of at most ten years, in date order (`bcbSgs.R3`).
fn windows(mut start: i64, end: i64) -> Vec<(i64, i64)> {
    let mut out = Vec::new();
    loop {
        let (year, month, day) = calendar::civil(start);
        // 29 February has no same day ten years later, and `day` gives 1 March for it.
        let last = calendar::day(year + 10, month, day) - 1;
        if last >= end {
            out.push((start, end));
            return out;
        }
        out.push((start, last));
        start = last + 1;
    }
}

/// The points of one window. A 404 with an `erro` object means there are none (`bcbSgs.R6`, `R7`).
fn window_points(client: &Client, path: &str) -> Result<Vec<SeriesPoint>, ApiError> {
    let reply = client.get(path, None)?;
    if reply.not_found {
        let body: Value = serde_json::from_str(&reply.body).unwrap_or_default();
        return if body.get("erro").is_some_and(Value::is_object) {
            Ok(Vec::new())
        } else {
            Err(ApiError {
                rule: "bcbSgs.R7",
                ..client.error(ApiErrorKind::NotFound, "HTTP 404")
            })
        };
    }
    let raw: Vec<RawPoint> = client.read(&reply.body)?;
    raw.into_iter()
        .map(|point| {
            calendar::parse(BRAZILIAN, &point.data)
                .filter(|_| is_decimal(&point.valor))
                .map(|n| SeriesPoint {
                    date: iso(calendar::civil(n)),
                    value: point.valor,
                })
                .ok_or_else(|| {
                    client.error(
                        ApiErrorKind::Upstream,
                        "a point is not a date and a decimal",
                    )
                })
        })
        .collect()
}

/// The points of series `code` from `start_date` to `end_date` (ISO dates, both included), in date
/// order. A range over ten years takes one request per ten years.
///
/// # Errors
///
/// `InvalidArgument` for a code below 1 or a start after the end; `InvalidInput` for a date that
/// does not exist; `NotFound` for a series that does not exist; else the kinds of C-ERR-2.
pub fn get_series(
    code: i64,
    start_date: &str,
    end_date: &str,
) -> Result<Vec<SeriesPoint>, ApiError> {
    get_series_with(code, start_date, end_date, ClientOptions::default())
}

/// [`get_series`] with options.
///
/// # Errors
///
/// As [`get_series`], and `InvalidArgument` for a timeout of 0.
pub fn get_series_with(
    code: i64,
    start_date: &str,
    end_date: &str,
    options: ClientOptions,
) -> Result<Vec<SeriesPoint>, ApiError> {
    series(FUNCTION, code, start_date, end_date, options)
}

/// The Selic daily rate, in percent a day: series 11 (`bcbSgs.selic`), in date order.
///
/// # Errors
///
/// As [`get_series`], with `bcbSgs.selic` as the function of each error.
pub fn selic(start_date: &str, end_date: &str) -> Result<Vec<SeriesPoint>, ApiError> {
    selic_with(start_date, end_date, ClientOptions::default())
}

/// [`selic`] with options.
///
/// # Errors
///
/// As [`selic`], and `InvalidArgument` for a timeout of 0.
pub fn selic_with(
    start_date: &str,
    end_date: &str,
    options: ClientOptions,
) -> Result<Vec<SeriesPoint>, ApiError> {
    series(SELIC_FUNCTION, SELIC_CODE, start_date, end_date, options)
}

/// The monthly IPCA change, in percent a month: series 433 (`bcbSgs.ipca`), in date order.
///
/// # Errors
///
/// As [`get_series`], with `bcbSgs.ipca` as the function of each error.
pub fn ipca(start_date: &str, end_date: &str) -> Result<Vec<SeriesPoint>, ApiError> {
    ipca_with(start_date, end_date, ClientOptions::default())
}

/// [`ipca`] with options.
///
/// # Errors
///
/// As [`ipca`], and `InvalidArgument` for a timeout of 0.
pub fn ipca_with(
    start_date: &str,
    end_date: &str,
    options: ClientOptions,
) -> Result<Vec<SeriesPoint>, ApiError> {
    series(IPCA_FUNCTION, 433, start_date, end_date, options)
}

/// The CDI daily rate, in percent a day: series 12 (`bcbSgs.cdi`), in date order.
///
/// # Errors
///
/// As [`get_series`], with `bcbSgs.cdi` as the function of each error.
pub fn cdi(start_date: &str, end_date: &str) -> Result<Vec<SeriesPoint>, ApiError> {
    cdi_with(start_date, end_date, ClientOptions::default())
}

/// [`cdi`] with options.
///
/// # Errors
///
/// As [`cdi`], and `InvalidArgument` for a timeout of 0.
pub fn cdi_with(
    start_date: &str,
    end_date: &str,
    options: ClientOptions,
) -> Result<Vec<SeriesPoint>, ApiError> {
    series(CDI_FUNCTION, 12, start_date, end_date, options)
}

/// The body of [`get_series`] and [`selic`]: `function` is the spec id the errors carry.
fn series(
    function: &'static str,
    code: i64,
    start_date: &str,
    end_date: &str,
    options: ClientOptions,
) -> Result<Vec<SeriesPoint>, ApiError> {
    let client = Client::new(function, BASE_URL, options)?;
    let refused =
        |kind, field, rule, message| ApiError::refused(kind, function, field, rule, message);
    if !(1..=MAX_CODE).contains(&code) {
        let message = "code must be 1 to 2^53 - 1";
        return Err(refused(
            ApiErrorKind::InvalidArgument,
            "code",
            "bcbSgs.R1",
            message,
        ));
    }
    let date = |field, text| {
        calendar::parse(ISO, text).ok_or_else(|| {
            refused(
                ApiErrorKind::InvalidInput,
                field,
                "bcbSgs.R2",
                "not an ISO date",
            )
        })
    };
    let start = date("startDate", start_date)?;
    let end = date("endDate", end_date)?;
    if start > end {
        let message = "startDate is after endDate";
        return Err(refused(
            ApiErrorKind::InvalidArgument,
            "startDate",
            "bcbSgs.R2",
            message,
        ));
    }
    let mut points = Vec::new();
    for (from, to) in windows(start, end) {
        let (from, to) = (brazilian(from), brazilian(to));
        let path = format!(
            "/dados/serie/bcdata.sgs.{code}/dados?formato=json&dataInicial={from}&dataFinal={to}"
        );
        points.extend(window_points(&client, &path)?);
    }
    points.sort_by(|a, b| a.date.cmp(&b.date));
    Ok(points)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn windows_never_pass_ten_years() {
        let day = |text| calendar::parse(ISO, text).unwrap();
        assert_eq!(
            windows(day("2012-02-29"), day("2030-01-01")),
            [
                (day("2012-02-29"), day("2022-02-28")),
                (day("2022-03-01"), day("2030-01-01"))
            ]
        );
        assert_eq!(windows(day("9995-01-01"), day("9999-12-31")).len(), 1);
        assert_eq!(windows(day("0001-01-01"), day("9999-12-31")).len(), 1000);
    }
}
