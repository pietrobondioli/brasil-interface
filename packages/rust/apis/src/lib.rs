//! Clients for Brazilian public APIs and services: Banco Central time series ([`bcb_sgs`]), PTAX
//! ([`bcb_ptax`]) and Focus ([`bcb_focus`]), IBGE localities and CNAE ([`ibge`]), `BrasilAPI`
//! ([`brasil_api`]) and addresses by CEP ([`cep`]). Calls are blocking (`ureq`, C-NET-1).
//!
//! Every function has a `_with` form that takes [`ClientOptions`]:
//!
//! ```no_run
//! use std::time::Duration;
//! use brasil_interface_apis::{ApiError, ClientOptions, ibge};
//!
//! let states = ibge::list_states()?;
//! let options = ClientOptions { timeout: Some(Duration::from_secs(3)), ..ClientOptions::default() };
//! let cities = ibge::list_municipalities_with("SP", options)?;
//! # Ok::<(), ApiError>(())
//! ```

/// The spec version this crate implements (C-VER-1).
pub const SPEC_VERSION: &str = "0.1.0";

pub mod bcb_focus;
pub mod bcb_ptax;
pub mod bcb_sgs;
pub mod brasil_api;
pub mod cep;
pub mod ibge;

mod calendar;
mod http;
mod text;

use std::fmt;
use std::time::Duration;

/// Options of every client (C-NET-2). `None` keeps the default.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct ClientOptions {
    /// Root of the API, to use a proxy or a test server. The default is the public host.
    pub base_url: Option<String>,
    /// Time for each request, body included. The default is 10 seconds.
    pub timeout: Option<Duration>,
    /// The `User-Agent` header. The default is `brasil-interface/<version>`.
    pub user_agent: Option<String>,
}

/// Error kinds of the API clients (C-ERR-2, C-ERR-4). A new kind can come in a later version, so a
/// `match` needs a `_` arm.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
#[non_exhaustive]
pub enum ApiErrorKind {
    /// Connection failed before a reply.
    Network,
    /// The request ran past the timeout.
    Timeout,
    /// HTTP 404.
    NotFound,
    /// HTTP 429.
    RateLimited,
    /// A missing or rejected key. No API here uses one yet.
    Auth,
    /// Any other HTTP error, or a reply whose body does not match.
    Upstream,
    /// A bad argument. No request was sent.
    InvalidArgument,
    /// A date that does not exist. No request was sent.
    InvalidInput,
}

impl ApiErrorKind {
    /// The stable kind name, as in the spec (`rate_limited`, `invalid_argument`, ...).
    #[must_use]
    pub const fn as_str(self) -> &'static str {
        match self {
            Self::Network => "network",
            Self::Timeout => "timeout",
            Self::NotFound => "not_found",
            Self::RateLimited => "rate_limited",
            Self::Auth => "auth",
            Self::Upstream => "upstream",
            Self::InvalidArgument => "invalid_argument",
            Self::InvalidInput => "invalid_input",
        }
    }
}

/// Error from an API client (C-ERR-3 fields).
#[derive(Debug, Clone, PartialEq, Eq)]
#[non_exhaustive]
pub struct ApiError {
    /// The kind, as in C-ERR-2.
    pub kind: ApiErrorKind,
    /// Spec id of the operation, e.g. `ibge.listStates`.
    pub function: &'static str,
    /// English message for humans.
    pub message: String,
    /// Id of the spec rule that failed, e.g. `bcbSgs.R7`, or the convention id of an option or
    /// network error, e.g. `C-ERR-2`. Always set (C-ERR-3).
    pub rule: &'static str,
    /// The argument name, for `InvalidArgument` and `InvalidInput`.
    pub field: Option<&'static str>,
    /// How long the API asked to wait, on `RateLimited`, when it said so.
    pub retry_after: Option<Duration>,
}

impl ApiError {
    fn new(
        kind: ApiErrorKind,
        function: &'static str,
        rule: &'static str,
        message: impl Into<String>,
    ) -> Self {
        Self {
            kind,
            function,
            message: message.into(),
            rule,
            field: None,
            retry_after: None,
        }
    }

    /// A bad argument or option, found before any request.
    fn refused(
        kind: ApiErrorKind,
        function: &'static str,
        field: &'static str,
        rule: &'static str,
        message: &str,
    ) -> Self {
        Self {
            field: Some(field),
            ..Self::new(kind, function, rule, message)
        }
    }
}

impl fmt::Display for ApiError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(
            f,
            "{} ({}): {}",
            self.function,
            self.kind.as_str(),
            self.message
        )
    }
}

impl std::error::Error for ApiError {}
