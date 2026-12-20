//! Clients for official Brazilian public APIs. Calls are blocking (`ureq`, C-NET-1).
//!
//! Every client has public `base_url`, `timeout` and `user_agent` fields. Build one with
//! struct update syntax: `Client { base_url: url, ..Client::default() }`.

pub mod ibge;

use std::fmt;
use std::thread;
use std::time::Duration;

/// C-ERR-2 network error kinds.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ErrorKind {
    /// Connection failed before a reply.
    Network,
    /// The request ran past the timeout.
    Timeout,
    /// HTTP 404.
    NotFound,
    /// HTTP 429.
    RateLimited,
    /// HTTP 401 or 403.
    Auth,
    /// Any other HTTP error, or a reply whose body does not match.
    Upstream,
    /// A bad argument. No request was sent.
    InvalidArgument,
}

impl ErrorKind {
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
        }
    }
}

/// Error from an API client (C-ERR-3 fields).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ApiError {
    /// The kind, as in C-ERR-2.
    pub kind: ErrorKind,
    /// Spec id of the operation, e.g. `ibge.listStates`.
    pub function: &'static str,
    /// English message for humans.
    pub message: String,
    /// The argument name, for `InvalidArgument`.
    pub field: Option<&'static str>,
    /// From the `Retry-After` header of a 429, when it is given in seconds.
    pub retry_after: Option<Duration>,
}

impl ApiError {
    fn new(kind: ErrorKind, function: &'static str, message: impl Into<String>) -> Self {
        Self {
            kind,
            function,
            message: message.into(),
            field: None,
            retry_after: None,
        }
    }

    fn invalid_argument(
        function: &'static str,
        field: &'static str,
        message: impl Into<String>,
    ) -> Self {
        Self {
            field: Some(field),
            ..Self::new(ErrorKind::InvalidArgument, function, message)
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

/// Retries for GET on network, timeout, 502, 503 and 504 (C-NET-3). Backoff is 250 ms, then 500 ms.
const RETRIES: u32 = 2;
const BACKOFF: Duration = Duration::from_millis(250);

/// Blocking GET with the retry policy. Returns the body of a 2xx reply.
pub(crate) fn get(
    function: &'static str,
    url: &str,
    timeout: Duration,
    user_agent: &str,
) -> Result<String, ApiError> {
    let agent: ureq::Agent = ureq::Agent::config_builder()
        .timeout_global(Some(timeout))
        .user_agent(user_agent)
        .http_status_as_error(false)
        .build()
        .into();
    let mut attempt = 0;
    loop {
        let (error, retryable) = match agent.get(url).call() {
            Err(error) => (transport_error(function, &error), true),
            Ok(mut reply) => {
                let status = reply.status().as_u16();
                if (200..300).contains(&status) {
                    match reply.body_mut().read_to_string() {
                        Ok(body) => return Ok(body),
                        Err(error) => (transport_error(function, &error), true),
                    }
                } else {
                    (
                        status_error(function, status, reply.headers()),
                        matches!(status, 502..=504),
                    )
                }
            }
        };
        if !retryable || attempt == RETRIES {
            return Err(error);
        }
        attempt += 1;
        thread::sleep(BACKOFF * attempt);
    }
}

fn transport_error(function: &'static str, error: &ureq::Error) -> ApiError {
    let kind = if matches!(error, ureq::Error::Timeout(_)) {
        ErrorKind::Timeout
    } else {
        ErrorKind::Network
    };
    ApiError::new(kind, function, error.to_string())
}

fn status_error(function: &'static str, status: u16, headers: &ureq::http::HeaderMap) -> ApiError {
    let message = format!("HTTP {status}");
    match status {
        401 | 403 => ApiError::new(ErrorKind::Auth, function, message),
        404 => ApiError::new(ErrorKind::NotFound, function, message),
        429 => ApiError {
            retry_after: headers
                .get("retry-after")
                .and_then(|value| value.to_str().ok())
                .and_then(|value| value.trim().parse::<u64>().ok())
                .map(Duration::from_secs),
            ..ApiError::new(ErrorKind::RateLimited, function, message)
        },
        _ => ApiError::new(ErrorKind::Upstream, function, message),
    }
}

/// A reply body that does not match the expected shape (C-ERR-2 `upstream`).
pub(crate) fn mismatch(function: &'static str, detail: impl fmt::Display) -> ApiError {
    ApiError::new(
        ErrorKind::Upstream,
        function,
        format!("body does not match the expected shape: {detail}"),
    )
}
