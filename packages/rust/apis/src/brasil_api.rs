//! `BrasilAPI`, a community service of Brazilian data (`brasilApi.R1`-`brasilApi.R20`).

use serde::Deserialize;
use serde::de::DeserializeOwned;

use crate::http::{Client, Refusal};
use crate::text::is_digits;
use crate::{ApiError, ApiErrorKind, ClientOptions};

mod records;

pub use records::{
    Bank, CnpjInfo, CptecDay, CptecForecast, DddInfo, DomainAvailability, FipeBrand, Holiday,
    IsbnBook, NcmCode, PixParticipant, Rate,
};

const BASE_URL: &str = "https://brasilapi.com.br";
const CNPJ_REFUSAL: Refusal = Refusal {
    field: "cnpj",
    rule: "brasilApi.R3",
};
const DDD_REFUSAL: Refusal = Refusal {
    field: "ddd",
    rule: "brasilApi.R6",
};
const ISBN_REFUSAL: Refusal = Refusal {
    field: "isbn",
    rule: "brasilApi.R11",
};

#[derive(Deserialize)]
struct RawAvailability {
    fqdn: String,
    status: String,
}

/// The `invalid_argument` for a bad argument, found before any request (C-ERR-3).
fn bad(function: &'static str, field: &'static str, rule: &'static str, message: &str) -> ApiError {
    ApiError::refused(
        ApiErrorKind::InvalidArgument,
        function,
        field,
        rule,
        message,
    )
}

/// The key of a value: trimmed, with the `strip` characters taken out, when `valid` takes it. Else
/// `invalid_argument` names `field`.
fn key_of(
    function: &'static str,
    field: &'static str,
    rule: &'static str,
    value: &str,
    strip: &[char],
    valid: fn(&str) -> bool,
) -> Result<String, ApiError> {
    let key: String = value
        .trim()
        .chars()
        .filter(|c| !strip.contains(c))
        .collect();
    if valid(&key) {
        return Ok(key);
    }
    Err(bad(
        function,
        field,
        rule,
        &format!("{field} has the wrong form"),
    ))
}

fn cnpj_form(key: &str) -> bool {
    is_digits(key, 14)
}

fn ddd_form(key: &str) -> bool {
    is_digits(key, 2)
}

fn ncm_form(key: &str) -> bool {
    is_digits(key, 8)
}

/// Nine digits and a check `X`, or 10 or 13 digits (`brasilApi.R11`).
fn isbn_form(key: &str) -> bool {
    key.strip_suffix(['X', 'x']).map_or_else(
        || is_digits(key, 10) || is_digits(key, 13),
        |head| is_digits(head, 9),
    )
}

/// The domain, trimmed and lower-cased in ASCII, when it is labels and then `.br`, at most 253
/// characters long (`brasilApi.R16`).
fn domain_key(value: &str) -> Option<String> {
    let key = value.trim().to_ascii_lowercase();
    let (names, tld) = key.rsplit_once('.')?;
    let ok = tld == "br" && names.split('.').all(is_label) && key.len() <= 253;
    ok.then_some(key)
}

/// One label of a domain: lower-case ASCII letters, digits and hyphens, no hyphen at either end.
fn is_label(label: &str) -> bool {
    !label.is_empty()
        && !label.starts_with('-')
        && !label.ends_with('-')
        && label
            .bytes()
            .all(|b| b.is_ascii_lowercase() || b.is_ascii_digit() || b == b'-')
}

/// The record of a 2xx reply, or `None` for a 404 reply (C-NULL-1).
fn record_or_none<T: DeserializeOwned>(
    client: &Client,
    path: &str,
    refusal: Option<Refusal>,
) -> Result<Option<T>, ApiError> {
    let reply = client.get(path, refusal)?;
    if reply.not_found {
        return Ok(None);
    }
    client.read(&reply.body).map(Some)
}

/// The list at `path`, as read from its 2xx reply. The caller sorts it (C-NULL-2).
fn list<T: DeserializeOwned>(client: &Client, path: &str) -> Result<Vec<T>, ApiError> {
    let body = client.get_body(path, None)?;
    client.read(&body)
}

/// The CNPJ of one company, with the 14 digits the route takes (`brasilApi.R3`).
///
/// # Errors
///
/// `InvalidArgument` when the CNPJ is not 14 digits; `InvalidInput` when the service refuses it;
/// else the kinds of C-ERR-2.
pub fn cnpj(cnpj: &str) -> Result<CnpjInfo, ApiError> {
    cnpj_with(cnpj, ClientOptions::default())
}

/// [`cnpj`] with options.
///
/// # Errors
///
/// As [`cnpj`], and `InvalidArgument` for a bad option.
pub fn cnpj_with(cnpj: &str, options: ClientOptions) -> Result<CnpjInfo, ApiError> {
    const FUNCTION: &str = "brasilApi.cnpj";
    let client = Client::new(FUNCTION, BASE_URL, options)?;
    let key = key_of(
        FUNCTION,
        "cnpj",
        "brasilApi.R3",
        cnpj,
        &['.', '/', '-', ' '],
        cnpj_form,
    )?;
    let body = client.get_body(&format!("/api/cnpj/v1/{key}"), Some(CNPJ_REFUSAL))?;
    client.read(&body)
}

/// Every bank and payment institution, by ISPB (`brasilApi.R5`).
///
/// # Errors
///
/// The kinds of C-ERR-2.
pub fn banks() -> Result<Vec<Bank>, ApiError> {
    banks_with(ClientOptions::default())
}

/// [`banks`] with options.
///
/// # Errors
///
/// As [`banks`], and `InvalidArgument` for a bad option.
pub fn banks_with(options: ClientOptions) -> Result<Vec<Bank>, ApiError> {
    let client = Client::new("brasilApi.banks", BASE_URL, options)?;
    let mut banks: Vec<Bank> = list(&client, "/api/banks/v1")?;
    banks.sort_by(|a, b| a.ispb.cmp(&b.ispb));
    Ok(banks)
}

/// The state and the cities of an area code, or `None` when there is no such DDD
/// (`brasilApi.R6`, `R7`).
///
/// # Errors
///
/// `InvalidArgument` when the DDD is not 2 digits; `InvalidInput` when the service refuses it; else
/// the kinds of C-ERR-2.
pub fn ddd(ddd: &str) -> Result<Option<DddInfo>, ApiError> {
    ddd_with(ddd, ClientOptions::default())
}

/// [`ddd`] with options.
///
/// # Errors
///
/// As [`ddd`], and `InvalidArgument` for a bad option.
pub fn ddd_with(ddd: &str, options: ClientOptions) -> Result<Option<DddInfo>, ApiError> {
    const FUNCTION: &str = "brasilApi.ddd";
    let client = Client::new(FUNCTION, BASE_URL, options)?;
    let key = key_of(FUNCTION, "ddd", "brasilApi.R6", ddd, &[], ddd_form)?;
    record_or_none(&client, &format!("/api/ddd/v1/{key}"), Some(DDD_REFUSAL))
}

/// The national holidays of one year, from 1900 to 2199 (`brasilApi.R8`, `R9`).
///
/// # Errors
///
/// `InvalidArgument` when the year is outside 1900 to 2199; else the kinds of C-ERR-2.
pub fn holidays(year: i64) -> Result<Vec<Holiday>, ApiError> {
    holidays_with(year, ClientOptions::default())
}

/// [`holidays`] with options.
///
/// # Errors
///
/// As [`holidays`], and `InvalidArgument` for a bad option.
pub fn holidays_with(year: i64, options: ClientOptions) -> Result<Vec<Holiday>, ApiError> {
    const FUNCTION: &str = "brasilApi.holidays";
    let client = Client::new(FUNCTION, BASE_URL, options)?;
    if !(1900..=2199).contains(&year) {
        return Err(bad(
            FUNCTION,
            "year",
            "brasilApi.R8",
            "year is outside 1900 to 2199",
        ));
    }
    let mut holidays: Vec<Holiday> = list(&client, &format!("/api/feriados/v1/{year}"))?;
    holidays.sort_by(|a, b| (&a.date, &a.name).cmp(&(&b.date, &b.name)));
    Ok(holidays)
}

/// The car brands of the FIPE table (`brasilApi.R10`). The price lookup is not specified (DEC-119).
///
/// # Errors
///
/// The kinds of C-ERR-2.
pub fn fipe() -> Result<Vec<FipeBrand>, ApiError> {
    fipe_with(ClientOptions::default())
}

/// [`fipe`] with options.
///
/// # Errors
///
/// As [`fipe`], and `InvalidArgument` for a bad option.
pub fn fipe_with(options: ClientOptions) -> Result<Vec<FipeBrand>, ApiError> {
    let client = Client::new("brasilApi.fipe", BASE_URL, options)?;
    let mut brands: Vec<FipeBrand> = list(&client, "/api/fipe/marcas/v1")?;
    brands.sort_by(|a, b| a.code.cmp(&b.code));
    Ok(brands)
}

/// One book by its ISBN, with the hyphens and spaces removed (`brasilApi.R11`, `R12`).
///
/// # Errors
///
/// `InvalidArgument` when the ISBN has the wrong form; `InvalidInput` when the service refuses its
/// check digit; else the kinds of C-ERR-2.
pub fn isbn(isbn: &str) -> Result<IsbnBook, ApiError> {
    isbn_with(isbn, ClientOptions::default())
}

/// [`isbn`] with options.
///
/// # Errors
///
/// As [`isbn`], and `InvalidArgument` for a bad option.
pub fn isbn_with(isbn: &str, options: ClientOptions) -> Result<IsbnBook, ApiError> {
    const FUNCTION: &str = "brasilApi.isbn";
    let client = Client::new(FUNCTION, BASE_URL, options)?;
    let key = key_of(
        FUNCTION,
        "isbn",
        "brasilApi.R11",
        isbn,
        &[' ', '-'],
        isbn_form,
    )?
    .to_ascii_uppercase();
    let body = client.get_body(&format!("/api/isbn/v1/{key}"), Some(ISBN_REFUSAL))?;
    client.read(&body)
}

/// One NCM code, or `None` when the code is not in the nomenclature (`brasilApi.R13`, `R14`).
///
/// # Errors
///
/// `InvalidArgument` when the code is not 8 digits; else the kinds of C-ERR-2.
pub fn ncm(code: &str) -> Result<Option<NcmCode>, ApiError> {
    ncm_with(code, ClientOptions::default())
}

/// [`ncm`] with options.
///
/// # Errors
///
/// As [`ncm`], and `InvalidArgument` for a bad option.
pub fn ncm_with(code: &str, options: ClientOptions) -> Result<Option<NcmCode>, ApiError> {
    const FUNCTION: &str = "brasilApi.ncm";
    let client = Client::new(FUNCTION, BASE_URL, options)?;
    let key = key_of(FUNCTION, "code", "brasilApi.R13", code, &['.'], ncm_form)?;
    record_or_none(&client, &format!("/api/ncm/v1/{key}"), None)
}

/// The institutions that take part in Pix, by ISPB (`brasilApi.R15`).
///
/// # Errors
///
/// The kinds of C-ERR-2.
pub fn pix_participants() -> Result<Vec<PixParticipant>, ApiError> {
    pix_participants_with(ClientOptions::default())
}

/// [`pix_participants`] with options.
///
/// # Errors
///
/// As [`pix_participants`], and `InvalidArgument` for a bad option.
pub fn pix_participants_with(options: ClientOptions) -> Result<Vec<PixParticipant>, ApiError> {
    let client = Client::new("brasilApi.pixParticipants", BASE_URL, options)?;
    let mut participants: Vec<PixParticipant> = list(&client, "/api/pix/v1/participants")?;
    participants.sort_by(|a, b| a.ispb.cmp(&b.ispb));
    Ok(participants)
}

/// Whether a `.br` domain is free to register (`brasilApi.R16`, `R17`). It is not RDAP (DEC-66).
///
/// # Errors
///
/// `InvalidArgument` when the name is not a `.br` domain; else the kinds of C-ERR-2.
pub fn registro_br_availability(domain: &str) -> Result<DomainAvailability, ApiError> {
    registro_br_availability_with(domain, ClientOptions::default())
}

/// [`registro_br_availability`] with options.
///
/// # Errors
///
/// As [`registro_br_availability`], and `InvalidArgument` for a bad option.
pub fn registro_br_availability_with(
    domain: &str,
    options: ClientOptions,
) -> Result<DomainAvailability, ApiError> {
    const FUNCTION: &str = "brasilApi.registroBrAvailability";
    let client = Client::new(FUNCTION, BASE_URL, options)?;
    let Some(key) = domain_key(domain) else {
        return Err(bad(
            FUNCTION,
            "domain",
            "brasilApi.R16",
            "domain is not a .br name",
        ));
    };
    let body = client.get_body(&format!("/api/registrobr/v1/{key}"), None)?;
    let raw: RawAvailability = client.read(&body)?;
    let available = match raw.status.as_str() {
        "AVAILABLE" => true,
        "REGISTERED" | "UNAVAILABLE" => false,
        _ => {
            let message = "the status is not one the service gives";
            return Err(client.error(ApiErrorKind::Upstream, message));
        }
    };
    Ok(DomainAvailability {
        domain: raw.fqdn,
        available,
    })
}

/// The reference rates and indexes, by name (`brasilApi.R18`).
///
/// # Errors
///
/// The kinds of C-ERR-2.
pub fn rates() -> Result<Vec<Rate>, ApiError> {
    rates_with(ClientOptions::default())
}

/// [`rates`] with options.
///
/// # Errors
///
/// As [`rates`], and `InvalidArgument` for a bad option.
pub fn rates_with(options: ClientOptions) -> Result<Vec<Rate>, ApiError> {
    let client = Client::new("brasilApi.rates", BASE_URL, options)?;
    let body = client.get_body("/api/taxas/v1", None)?;
    let mut rates: Vec<Rate> = client.read(&records::numbers_as_text(&body))?;
    rates.sort_by(|a, b| a.name.cmp(&b.name));
    Ok(rates)
}

/// The forecast of a CPTEC city by its city code, or `None` when there is no such city
/// (`brasilApi.R19`, `R20`). It takes a code, not a name (DEC-122).
///
/// # Errors
///
/// `InvalidArgument` when the code is not above 0; else the kinds of C-ERR-2.
pub fn cptec(city_id: i64) -> Result<Option<CptecForecast>, ApiError> {
    cptec_with(city_id, ClientOptions::default())
}

/// [`cptec`] with options.
///
/// # Errors
///
/// As [`cptec`], and `InvalidArgument` for a bad option.
pub fn cptec_with(city_id: i64, options: ClientOptions) -> Result<Option<CptecForecast>, ApiError> {
    const FUNCTION: &str = "brasilApi.cptec";
    let client = Client::new(FUNCTION, BASE_URL, options)?;
    if city_id <= 0 {
        return Err(bad(
            FUNCTION,
            "cityId",
            "brasilApi.R19",
            "cityId is not above 0",
        ));
    }
    record_or_none(
        &client,
        &format!("/api/cptec/v1/clima/previsao/{city_id}"),
        None,
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_rate_is_a_short_decimal_string() {
        let rate = |json: &str| {
            serde_json::from_str::<Rate>(&records::numbers_as_text(json)).map(|r| r.value)
        };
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
            records::numbers_as_text(r#"{"a":"1e-3, 2","b":[1.50,-0]}"#),
            r#"{"a":"1e-3, 2","b":[{"\u0001":"1.50"},{"\u0001":"-0"}]}"#
        );
        assert_eq!(records::numbers_as_text(r#""x\"1""#), r#""x\"1""#);
    }

    #[test]
    fn a_nullable_field_must_be_sent() {
        let bank = |json: &str| serde_json::from_str::<Bank>(json).is_ok();
        let base = r#""ispb":"1","name":"n","fullName":"f""#;
        assert!(bank(&format!(r#"{{{base},"code":null}}"#)));
        assert!(!bank(&format!("{{{base}}}")));
    }

    #[test]
    fn a_domain_has_labels_and_ends_in_br() {
        assert_eq!(
            domain_key(" GOOGLE.com.br ").as_deref(),
            Some("google.com.br")
        );
        assert_eq!(domain_key("a.br").as_deref(), Some("a.br"));
        for bad in [
            "exemplo.com",
            "br",
            ".br",
            "a..br",
            "-a.br",
            "a-.br",
            "a_b.br",
        ] {
            assert_eq!(domain_key(bad), None, "{bad}");
        }
    }

    #[test]
    fn an_isbn_ends_in_x_or_is_all_digits() {
        assert!(isbn_form("080442957X"));
        assert!(isbn_form("8535902775"));
        assert!(isbn_form("9788535902778"));
        assert!(!isbn_form("12345"));
        assert!(!isbn_form("97885359027X8"));
    }
}
