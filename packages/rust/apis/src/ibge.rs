//! IBGE localities and CNAE (`ibge.R1`-`ibge.R14`).

use serde::{Deserialize, Deserializer};

use crate::http::Client;
use crate::{ApiError, ApiErrorKind, ClientOptions};

const BASE_URL: &str = "https://servicodados.ibge.gov.br";

const UFS: [&str; 27] = [
    "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA", "PB", "PR",
    "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO",
];

/// Options for [`list_states_with`].
pub type ListStatesOptions = ClientOptions;
/// Options for [`list_regions_with`].
pub type ListRegionsOptions = ClientOptions;
/// Options for [`list_municipalities_with`].
pub type ListMunicipalitiesOptions = ClientOptions;
/// Options for [`get_municipality_with`].
pub type GetMunicipalityOptions = ClientOptions;
/// Options for [`get_cnae_with`].
pub type GetCnaeOptions = ClientOptions;

/// One of the five regions.
#[derive(Debug, Clone, PartialEq, Eq, Deserialize)]
pub struct Region {
    /// The IBGE code.
    #[serde(rename(deserialize = "id"), deserialize_with = "id")]
    pub ibge_code: String,
    /// The short name, such as `SE`.
    #[serde(rename(deserialize = "sigla"))]
    pub code: String,
    /// The name, such as `Sudeste`.
    #[serde(rename(deserialize = "nome"))]
    pub name: String,
}

/// A state, or the Distrito Federal.
#[derive(Debug, Clone, PartialEq, Eq, Deserialize)]
pub struct State {
    /// The two-digit IBGE code.
    #[serde(rename(deserialize = "id"), deserialize_with = "id")]
    pub ibge_code: String,
    /// The UF.
    #[serde(rename(deserialize = "sigla"))]
    pub uf: String,
    /// The name.
    #[serde(rename(deserialize = "nome"))]
    pub name: String,
    /// The region it is in.
    #[serde(rename(deserialize = "regiao"))]
    pub region: Region,
}

/// A municipality.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Municipality {
    /// The 7-digit IBGE code.
    pub ibge_code: String,
    /// The name.
    pub name: String,
    /// The UF.
    pub uf: String,
}

/// A CNAE subclass.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CnaeSubclass {
    /// The 7-digit code.
    pub code: String,
    /// The description, in Portuguese.
    pub description: String,
    /// The code of the class it is in.
    pub class_code: String,
    /// The notes IBGE lists for it.
    pub observations: Vec<String>,
}

/// An id, which the API writes as a number or as text, as text.
fn id<'de, D: Deserializer<'de>>(deserializer: D) -> Result<String, D::Error> {
    #[derive(Deserialize)]
    #[serde(untagged)]
    enum Id {
        Number(u64),
        Text(String),
    }
    Ok(match Id::deserialize(deserializer)? {
        Id::Number(n) => n.to_string(),
        Id::Text(s) => s,
    })
}

/// The UF is read under `regiao-imediata`: `microrregiao` is null for some municipalities (R8).
#[derive(Deserialize)]
struct RawMunicipality {
    #[serde(deserialize_with = "id")]
    id: String,
    nome: String,
    #[serde(rename = "regiao-imediata")]
    immediate: RawImmediateRegion,
}

#[derive(Deserialize)]
struct RawImmediateRegion {
    #[serde(rename = "regiao-intermediaria")]
    intermediate: RawIntermediateRegion,
}

#[derive(Deserialize)]
struct RawIntermediateRegion {
    #[serde(rename = "UF")]
    uf: RawUf,
}

#[derive(Deserialize)]
struct RawUf {
    sigla: String,
}

#[derive(Deserialize)]
struct RawCnae {
    #[serde(deserialize_with = "id")]
    id: String,
    descricao: String,
    classe: RawClass,
    observacoes: Vec<String>,
}

#[derive(Deserialize)]
struct RawClass {
    #[serde(deserialize_with = "id")]
    id: String,
}

impl From<RawMunicipality> for Municipality {
    fn from(raw: RawMunicipality) -> Self {
        Self {
            ibge_code: raw.id,
            name: raw.nome,
            uf: raw.immediate.intermediate.uf.sigla,
        }
    }
}

impl From<RawCnae> for CnaeSubclass {
    fn from(raw: RawCnae) -> Self {
        Self {
            code: raw.id,
            description: raw.descricao,
            class_code: raw.classe.id,
            observations: raw.observacoes,
        }
    }
}

/// The canonical UF (`ibge.R1`, C-NORM-9). `str::trim` strips exactly the C-NORM-2 spaces.
fn uf_of(function: &'static str, value: &str) -> Result<&'static str, ApiError> {
    let known = UFS
        .into_iter()
        .find(|uf| uf.eq_ignore_ascii_case(value.trim()));
    known.ok_or_else(|| {
        let message = "uf is not one of the 27 codes";
        ApiError::refused(ApiErrorKind::InvalidArgument, function, "uf", message)
    })
}

/// A code of 7 ASCII digits (`ibge.R2`).
fn code_of<'a>(function: &'static str, value: &'a str) -> Result<&'a str, ApiError> {
    let code = value.trim();
    if code.len() == 7 && code.bytes().all(|b| b.is_ascii_digit()) {
        return Ok(code);
    }
    let message = "code is not 7 digits";
    Err(ApiError::refused(
        ApiErrorKind::InvalidArgument,
        function,
        "code",
        message,
    ))
}

/// The 27 states and their regions, by UF.
///
/// # Errors
///
/// The kinds of C-ERR-2.
pub fn list_states() -> Result<Vec<State>, ApiError> {
    list_states_with(ListStatesOptions::default())
}

/// [`list_states`] with options.
///
/// # Errors
///
/// As [`list_states`], and `InvalidArgument` for a timeout of 0.
pub fn list_states_with(options: ListStatesOptions) -> Result<Vec<State>, ApiError> {
    let client = Client::new("ibge.listStates", BASE_URL, options)?;
    let body = client.get_body("/api/v1/localidades/estados")?;
    let mut states: Vec<State> = client.read(&body)?;
    states.sort_by(|a, b| a.uf.cmp(&b.uf));
    Ok(states)
}

/// The five regions, by code.
///
/// # Errors
///
/// The kinds of C-ERR-2.
pub fn list_regions() -> Result<Vec<Region>, ApiError> {
    list_regions_with(ListRegionsOptions::default())
}

/// [`list_regions`] with options.
///
/// # Errors
///
/// As [`list_regions`], and `InvalidArgument` for a timeout of 0.
pub fn list_regions_with(options: ListRegionsOptions) -> Result<Vec<Region>, ApiError> {
    let client = Client::new("ibge.listRegions", BASE_URL, options)?;
    let body = client.get_body("/api/v1/localidades/regioes")?;
    let mut regions: Vec<Region> = client.read(&body)?;
    regions.sort_by(|a, b| a.code.cmp(&b.code));
    Ok(regions)
}

/// The municipalities of a UF, by IBGE code.
///
/// # Errors
///
/// `InvalidArgument` when `uf` is not one of the 27 codes; else the kinds of C-ERR-2.
pub fn list_municipalities(uf: &str) -> Result<Vec<Municipality>, ApiError> {
    list_municipalities_with(uf, ListMunicipalitiesOptions::default())
}

/// [`list_municipalities`] with options.
///
/// # Errors
///
/// As [`list_municipalities`], and `InvalidArgument` for a timeout of 0.
pub fn list_municipalities_with(
    uf: &str,
    options: ListMunicipalitiesOptions,
) -> Result<Vec<Municipality>, ApiError> {
    const FUNCTION: &str = "ibge.listMunicipalities";
    let client = Client::new(FUNCTION, BASE_URL, options)?;
    let uf = uf_of(FUNCTION, uf)?;
    let body = client.get_body(&format!("/api/v1/localidades/estados/{uf}/municipios"))?;
    let raw: Vec<RawMunicipality> = client.read(&body)?;
    let mut municipalities: Vec<Municipality> = raw.into_iter().map(Into::into).collect();
    municipalities.sort_by(|a, b| a.ibge_code.cmp(&b.ibge_code));
    Ok(municipalities)
}

/// The record behind a code, or `None` for the empty list the API gives for an unknown one
/// (`ibge.R11`).
fn one<Raw: serde::de::DeserializeOwned, T: From<Raw>>(
    client: &Client,
    path: &str,
) -> Result<Option<T>, ApiError> {
    let body = client.get_body(path)?;
    if body.trim() == "[]" {
        return Ok(None);
    }
    client.read::<Raw>(&body).map(|raw| Some(raw.into()))
}

/// The municipality with a 7-digit IBGE code, or `None` when IBGE has none.
///
/// # Errors
///
/// `InvalidArgument` when the code is not 7 digits; else the kinds of C-ERR-2.
pub fn get_municipality(code: &str) -> Result<Option<Municipality>, ApiError> {
    get_municipality_with(code, GetMunicipalityOptions::default())
}

/// [`get_municipality`] with options.
///
/// # Errors
///
/// As [`get_municipality`], and `InvalidArgument` for a timeout of 0.
pub fn get_municipality_with(
    code: &str,
    options: GetMunicipalityOptions,
) -> Result<Option<Municipality>, ApiError> {
    const FUNCTION: &str = "ibge.getMunicipality";
    let client = Client::new(FUNCTION, BASE_URL, options)?;
    let code = code_of(FUNCTION, code)?;
    let path = format!("/api/v1/localidades/municipios/{code}");
    one::<RawMunicipality, _>(&client, &path)
}

/// The CNAE subclass with a 7-digit code, or `None` when IBGE has none.
///
/// # Errors
///
/// `InvalidArgument` when the code is not 7 digits; else the kinds of C-ERR-2.
pub fn get_cnae(code: &str) -> Result<Option<CnaeSubclass>, ApiError> {
    get_cnae_with(code, GetCnaeOptions::default())
}

/// [`get_cnae`] with options.
///
/// # Errors
///
/// As [`get_cnae`], and `InvalidArgument` for a timeout of 0.
pub fn get_cnae_with(
    code: &str,
    options: GetCnaeOptions,
) -> Result<Option<CnaeSubclass>, ApiError> {
    const FUNCTION: &str = "ibge.getCnae";
    let client = Client::new(FUNCTION, BASE_URL, options)?;
    let code = code_of(FUNCTION, code)?;
    one::<RawCnae, _>(&client, &format!("/api/v2/cnae/subclasses/{code}"))
}
