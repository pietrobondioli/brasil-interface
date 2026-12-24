//! Addresses by CEP from `ViaCEP` or `BrasilAPI`, and `ViaCEP`'s search by UF, city and street
//! (`cep.R1`-`cep.R28`).

use std::time::Duration;

use serde::Deserialize;
use serde_json::Value;

use crate::http::Client;
use crate::text::{is_digits, uf_of, within_cap};
use crate::{ApiError, ApiErrorKind, ClientOptions};

const VIA_CEP: &str = "https://viacep.com.br";
const BRASIL_API: &str = "https://brasilapi.com.br";

/// A Brazilian address, with only the fields both providers give (`cep.R24`, DEC-159).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CepAddress {
    /// The CEP, eight digits, no hyphen.
    pub cep: String,
    /// The UF, such as `SP`.
    pub uf: String,
    /// The city.
    pub city: String,
    /// The neighbourhood, empty when the provider has none.
    pub neighborhood: String,
    /// The street, empty when the provider has none.
    pub street: String,
}

/// The provider of `get_address_info` (DEC-158).
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub enum Provider {
    /// `ViaCEP`, which answers an unknown CEP exactly (`cep.R26`). The default.
    #[default]
    ViaCep,
    /// `BrasilAPI`. Its 404 also covers an outage, so `None` is only a likely answer (`cep.R27`).
    BrasilApi,
}

/// Options of [`get_address_info_with`]: the provider, and the client options (C-NET-5). A `base_url`
/// of `None` is the root of the chosen provider.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct GetAddressInfoOptions {
    /// The provider. The default is `ViaCep`.
    pub provider: Provider,
    /// The root of the provider, to use a proxy or a test server. `None` is its public host.
    pub base_url: Option<String>,
    /// Time for each request, body included. The default is 10 seconds.
    pub timeout: Option<Duration>,
    /// The `User-Agent` header. The default is `brasil-interface/<version>`.
    pub user_agent: Option<String>,
}

impl From<ClientOptions> for GetAddressInfoOptions {
    fn from(options: ClientOptions) -> Self {
        let ClientOptions {
            base_url,
            timeout,
            user_agent,
        } = options;
        Self {
            provider: Provider::ViaCep,
            base_url,
            timeout,
            user_agent,
        }
    }
}

#[derive(Deserialize)]
struct RawViaCep {
    cep: String,
    uf: String,
    localidade: String,
    bairro: String,
    logradouro: String,
}

#[derive(Deserialize)]
struct RawBrasilApi {
    cep: String,
    state: String,
    city: String,
    neighborhood: String,
    street: String,
}

impl RawViaCep {
    /// The fields of a `ViaCEP` address (`cep.R25`). The hyphen goes, once.
    fn into_address(self, client: &Client) -> Result<CepAddress, ApiError> {
        Ok(CepAddress {
            cep: eight_digits(client, &self.cep.replacen('-', "", 1))?,
            uf: self.uf,
            city: self.localidade,
            neighborhood: self.bairro,
            street: self.logradouro,
        })
    }
}

impl RawBrasilApi {
    /// The fields of a `BrasilAPI` address (`cep.R25`).
    fn into_address(self, client: &Client) -> Result<CepAddress, ApiError> {
        Ok(CepAddress {
            cep: eight_digits(client, &self.cep)?,
            uf: self.state,
            city: self.city,
            neighborhood: self.neighborhood,
            street: self.street,
        })
    }
}

/// The CEP of a reply, which must be eight digits (`cep.R25`), else `upstream`.
fn eight_digits(client: &Client, cep: &str) -> Result<String, ApiError> {
    if is_digits(cep, 8) {
        return Ok(cep.to_owned());
    }
    let message = "the reply has a CEP without 8 digits";
    Err(client.error(ApiErrorKind::Upstream, message))
}

/// The CEP once trimmed and without its separators, or `invalid_input`: over the cap or not 8
/// digits is `cep.R1`, a symbol `cep.R2`, an ASCII letter `cep.R3` (the rules of core `cep`).
fn cep_key(function: &'static str, value: &str) -> Result<String, ApiError> {
    let key: String = value
        .trim()
        .chars()
        .filter(|c| !matches!(c, '.' | '-' | ' '))
        .collect();
    let rule = if !within_cap(value) {
        "cep.R1"
    } else if key.chars().any(|c| !c.is_ascii_alphanumeric()) {
        "cep.R2"
    } else if key.chars().any(|c| c.is_ascii_alphabetic()) {
        "cep.R3"
    } else if !is_digits(&key, 8) {
        "cep.R1"
    } else {
        return Ok(key);
    };
    Err(ApiError::refused(
        ApiErrorKind::InvalidInput,
        function,
        "cep",
        rule,
        "cep has the wrong shape",
    ))
}

/// A search term once trimmed, or `invalid_input` when it has fewer than 3 characters (`cep.R13`),
/// or more than 256 code points, counted before the trim (C-NORM-8).
fn term_of(function: &'static str, field: &'static str, value: &str) -> Result<String, ApiError> {
    if !within_cap(value) {
        let message = format!("{field} is over 256 code points");
        return Err(ApiError::refused(
            ApiErrorKind::InvalidInput,
            function,
            field,
            "cep.R13",
            &message,
        ));
    }
    let term = value.trim();
    if term.chars().count() >= 3 {
        return Ok(term.to_owned());
    }
    let message = format!("{field} has fewer than 3 characters");
    Err(ApiError::refused(
        ApiErrorKind::InvalidInput,
        function,
        field,
        "cep.R13",
        &message,
    ))
}

/// `text` as `encodeURIComponent` writes it (`cep.R28`): each UTF-8 byte that is not a letter, a
/// digit or one of `-_.!~*'()` becomes `%XX`.
fn encode(text: &str) -> String {
    text.bytes()
        .map(|byte| {
            if byte.is_ascii_alphanumeric() || b"-_.!~*'()".contains(&byte) {
                char::from(byte).to_string()
            } else {
                format!("%{byte:02X}")
            }
        })
        .collect()
}

/// `ViaCEP` answers 200 with `erro` set to `"true"` or `true` when it does not have the CEP (`cep.R26`).
fn is_not_found(reply: &Value) -> bool {
    reply
        .get("erro")
        .is_some_and(|erro| *erro == "true" || *erro == Value::Bool(true))
}

/// The address of one CEP, or `None` when the provider does not have it (`cep.R11`, `R26`, `R27`).
///
/// # Errors
///
/// `InvalidInput` when the CEP is not 8 digits; else the kinds of C-ERR-2.
pub fn get_address_info(cep: &str) -> Result<Option<CepAddress>, ApiError> {
    get_address_info_with(cep, GetAddressInfoOptions::default())
}

/// [`get_address_info`] with options. A [`ClientOptions`] alone also works, and gives the default
/// provider (C-NET-5).
///
/// # Errors
///
/// As [`get_address_info`], and `InvalidArgument` for a bad option.
pub fn get_address_info_with(
    cep: &str,
    options: impl Into<GetAddressInfoOptions>,
) -> Result<Option<CepAddress>, ApiError> {
    const FUNCTION: &str = "cep.getAddressInfo";
    let GetAddressInfoOptions {
        provider,
        base_url,
        timeout,
        user_agent,
    } = options.into();
    let default_url = match provider {
        Provider::ViaCep => VIA_CEP,
        Provider::BrasilApi => BRASIL_API,
    };
    let options = ClientOptions {
        base_url,
        timeout,
        user_agent,
    };
    let client = Client::new(FUNCTION, default_url, options)?;
    let key = cep_key(FUNCTION, cep)?;
    match provider {
        Provider::ViaCep => {
            let body = client.get_body(&format!("/ws/{key}/json/"), None)?;
            if is_not_found(&client.read::<Value>(&body)?) {
                return Ok(None);
            }
            client
                .read::<RawViaCep>(&body)?
                .into_address(&client)
                .map(Some)
        }
        Provider::BrasilApi => {
            let reply = client.get(&format!("/api/cep/v2/{key}"), None)?;
            if reply.not_found {
                return Ok(None);
            }
            client
                .read::<RawBrasilApi>(&reply.body)?
                .into_address(&client)
                .map(Some)
        }
    }
}

/// The addresses that `ViaCEP` gives for a UF, city and street, in its order (`cep.R14`, `R28`).
///
/// # Errors
///
/// `InvalidArgument` when the UF is not one of the 27; `InvalidInput` when the city or the street
/// has fewer than 3 characters; else the kinds of C-ERR-2.
pub fn get_info_by_address(
    uf: &str,
    city: &str,
    street: &str,
) -> Result<Vec<CepAddress>, ApiError> {
    get_info_by_address_with(uf, city, street, ClientOptions::default())
}

/// [`get_info_by_address`] with options.
///
/// # Errors
///
/// As [`get_info_by_address`], and `InvalidArgument` for a bad option.
pub fn get_info_by_address_with(
    uf: &str,
    city: &str,
    street: &str,
    options: ClientOptions,
) -> Result<Vec<CepAddress>, ApiError> {
    const FUNCTION: &str = "cep.getInfoByAddress";
    let client = Client::new(FUNCTION, VIA_CEP, options)?;
    let state = uf_of(FUNCTION, uf)?;
    let town = term_of(FUNCTION, "city", city)?;
    let road = term_of(FUNCTION, "street", street)?;
    let path = format!("/ws/{state}/{}/{}/json/", encode(&town), encode(&road));
    let body = client.get_body(&path, None)?;
    let items: Vec<RawViaCep> = client.read(&body)?;
    items
        .into_iter()
        .map(|raw| raw.into_address(&client))
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_search_term_is_encoded_as_encode_uri_component_does() {
        assert_eq!(encode("São Paulo"), "S%C3%A3o%20Paulo");
        assert_eq!(encode("a-b_c.d!e~f*g'h(i)"), "a-b_c.d!e~f*g'h(i)");
        assert_eq!(encode("a/b?c"), "a%2Fb%3Fc");
    }

    #[test]
    fn a_cep_is_eight_digits_after_its_separators_go() {
        assert_eq!(
            cep_key("f", " 01001-000 ").ok().as_deref(),
            Some("01001000")
        );
        assert_eq!(cep_key("f", "01.001.000").ok().as_deref(), Some("01001000"));
        assert!(cep_key("f", "1310100").is_err());
        assert!(cep_key("f", "0100100A").is_err());
    }

    #[test]
    fn erro_marks_a_not_found_viacep_reply() {
        assert!(is_not_found(&serde_json::json!({"erro": "true"})));
        assert!(is_not_found(&serde_json::json!({"erro": true})));
        assert!(!is_not_found(&serde_json::json!({"erro": "false"})));
        assert!(!is_not_found(&serde_json::json!([])));
    }
}
