//! IBGE localidades API (DEC-52). Operations: `ibge.listStates`, `ibge.listRegions`,
//! `ibge.listMunicipalities(uf)`, `ibge.getMunicipality(code)`. Shapes: `spec-draft/apis/ibge/operations.md`.

use std::time::Duration;

use serde::Serialize;
use serde::de::DeserializeOwned;
use serde_json::Value;

use crate::{ApiError, mismatch};

/// The official IBGE localidades base URL.
pub const BASE_URL: &str = "https://servicodados.ibge.gov.br/api/v1/localidades";

/// The 27 unidades da federação (IBGE sigla). `listMunicipalities` checks its argument against this list (C-NORM-9).
const UFS: [&str; 27] = [
    "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA", "PB", "PR",
    "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO",
];

/// Blocking IBGE client. `Client::default()` uses the official host, a 10 s timeout and `brasil-interface/<version>`.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Client {
    /// API root, without a trailing slash.
    pub base_url: String,
    /// Timeout for the whole request.
    pub timeout: Duration,
    /// Sent as the `User-Agent` header.
    pub user_agent: String,
}

impl Default for Client {
    fn default() -> Self {
        Self {
            base_url: BASE_URL.to_owned(),
            timeout: Duration::from_secs(10),
            user_agent: format!("brasil-interface/{}", env!("CARGO_PKG_VERSION")),
        }
    }
}

/// An IBGE region (`regiao`). `code` is the sigla (`N`, `NE`, `SE`, `S`, `CO`).
#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct Region {
    /// IBGE id.
    pub id: u32,
    /// The sigla, e.g. `SE`.
    pub code: String,
    /// The name, e.g. `Sudeste`.
    pub name: String,
}

/// A unidade da federação. `code` is the two-letter sigla (`SP`).
#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct State {
    /// IBGE id.
    pub id: u32,
    /// The two-letter sigla, e.g. `SP`.
    pub code: String,
    /// The name, e.g. `São Paulo`.
    pub name: String,
    /// The region the state belongs to.
    pub region: Region,
}

/// A município. `id` is the 7-digit IBGE code as a string. `uf` is the state sigla.
#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct Municipality {
    /// The 7-digit IBGE code.
    pub id: String,
    /// The name.
    pub name: String,
    /// The state sigla.
    pub uf: String,
}

#[derive(serde::Deserialize)]
struct RawRegion {
    id: u32,
    sigla: String,
    nome: String,
}

#[derive(serde::Deserialize)]
struct RawState {
    id: u32,
    sigla: String,
    nome: String,
    regiao: RawRegion,
}

#[derive(serde::Deserialize)]
struct RawUf {
    sigla: String,
}

#[derive(serde::Deserialize)]
struct RawMesoregion {
    #[serde(rename = "UF")]
    uf: RawUf,
}

#[derive(serde::Deserialize)]
struct RawMicroregion {
    mesorregiao: RawMesoregion,
}

#[derive(serde::Deserialize)]
struct RawMunicipality {
    id: u32,
    nome: String,
    microrregiao: RawMicroregion,
}

impl From<RawRegion> for Region {
    fn from(raw: RawRegion) -> Self {
        Self {
            id: raw.id,
            code: raw.sigla,
            name: raw.nome,
        }
    }
}

impl From<RawState> for State {
    fn from(raw: RawState) -> Self {
        Self {
            id: raw.id,
            code: raw.sigla,
            name: raw.nome,
            region: raw.regiao.into(),
        }
    }
}

impl From<RawMunicipality> for Municipality {
    fn from(raw: RawMunicipality) -> Self {
        Self {
            id: raw.id.to_string(),
            name: raw.nome,
            uf: raw.microrregiao.mesorregiao.uf.sigla,
        }
    }
}

impl Client {
    /// All states, in the order IBGE returns them. `GET /estados`.
    ///
    /// # Errors
    /// Returns an [`ApiError`] for network, timeout, rate-limit, auth and upstream failures.
    pub fn list_states(&self) -> Result<Vec<State>, ApiError> {
        let raw: Vec<RawState> = self.get_json("ibge.listStates", "estados")?;
        Ok(raw.into_iter().map(State::from).collect())
    }

    /// All five regions. `GET /regioes`.
    ///
    /// # Errors
    /// Returns an [`ApiError`] for network, timeout, rate-limit, auth and upstream failures.
    pub fn list_regions(&self) -> Result<Vec<Region>, ApiError> {
        let raw: Vec<RawRegion> = self.get_json("ibge.listRegions", "regioes")?;
        Ok(raw.into_iter().map(Region::from).collect())
    }

    /// Municipalities of one state. `uf` is trimmed and case-insensitive (C-NORM-9).
    /// `GET /estados/{UF}/municipios`.
    ///
    /// # Errors
    /// Returns `InvalidArgument` (field `uf`) for a value that is not one of the 27 UFs, and no request is sent.
    /// Otherwise returns an [`ApiError`] for network, timeout, rate-limit, auth and upstream failures.
    pub fn list_municipalities(&self, uf: &str) -> Result<Vec<Municipality>, ApiError> {
        const FUNCTION: &str = "ibge.listMunicipalities";
        let uf = uf.trim().to_ascii_uppercase();
        let uf = UFS
            .iter()
            .copied()
            .find(|known| *known == uf)
            .ok_or_else(|| {
                ApiError::invalid_argument(FUNCTION, "uf", "expected one of the 27 UF siglas")
            })?;
        let raw: Vec<RawMunicipality> =
            self.get_json(FUNCTION, &format!("estados/{uf}/municipios"))?;
        Ok(raw.into_iter().map(Municipality::from).collect())
    }

    /// One municipality by its 7-digit IBGE code. `GET /municipios/{id}`.
    ///
    /// The live API answers an unknown but well-formed code with `200 []`, so that maps to `Ok(None)`.
    ///
    /// # Errors
    /// Returns `InvalidArgument` (field `code`) unless the trimmed code is exactly 7 ASCII digits, and no request is sent.
    /// Otherwise returns an [`ApiError`] for network, timeout, rate-limit, auth and upstream failures.
    pub fn get_municipality(&self, code: &str) -> Result<Option<Municipality>, ApiError> {
        const FUNCTION: &str = "ibge.getMunicipality";
        let code = code.trim();
        if code.len() != 7 || !code.bytes().all(|byte| byte.is_ascii_digit()) {
            return Err(ApiError::invalid_argument(
                FUNCTION,
                "code",
                "expected 7 ASCII digits",
            ));
        }
        match self.get_json::<Value>(FUNCTION, &format!("municipios/{code}"))? {
            Value::Array(items) if items.is_empty() => Ok(None),
            value @ Value::Object(_) => {
                let raw: RawMunicipality =
                    serde_json::from_value(value).map_err(|error| mismatch(FUNCTION, error))?;
                Ok(Some(Municipality::from(raw)))
            }
            _ => Err(mismatch(FUNCTION, "expected an object or an empty array")),
        }
    }

    fn get_json<T: DeserializeOwned>(
        &self,
        function: &'static str,
        path: &str,
    ) -> Result<T, ApiError> {
        let url = format!("{}/{path}", self.base_url.trim_end_matches('/'));
        let body = crate::get(function, &url, self.timeout, &self.user_agent)?;
        serde_json::from_str(&body).map_err(|error| mismatch(function, error))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::ErrorKind;

    #[test]
    fn default_user_agent_carries_the_version() {
        assert_eq!(
            Client::default().user_agent,
            format!("brasil-interface/{}", env!("CARGO_PKG_VERSION"))
        );
    }

    #[test]
    fn bad_arguments_fail_before_any_request() {
        // Port 9 is never served here, so a request would fail with `network`, not `invalid_argument`.
        let client = Client {
            base_url: "http://127.0.0.1:9".to_owned(),
            ..Client::default()
        };
        let error = client.list_municipalities("XX").unwrap_err();
        assert_eq!(
            (error.kind, error.field),
            (ErrorKind::InvalidArgument, Some("uf"))
        );
        let error = client.get_municipality("abc").unwrap_err();
        assert_eq!(
            (error.kind, error.field),
            (ErrorKind::InvalidArgument, Some("code"))
        );
        let error = client.get_municipality("355030").unwrap_err();
        assert_eq!(error.kind, ErrorKind::InvalidArgument);
    }
}
