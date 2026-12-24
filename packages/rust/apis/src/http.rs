//! One call's client: its options, the GET with retries, and the reading of replies.

use std::fmt;
use std::thread;
use std::time::{Duration, SystemTime};

use serde::de::DeserializeOwned;

use crate::{ApiError, ApiErrorKind, ClientOptions, calendar};

const TIMEOUT: Duration = Duration::from_secs(10);
/// A year. The HTTP library adds the timeout to a clock, which a much longer one overflows.
const LONGEST: Duration = Duration::from_hours(24 * 365);
/// Waits before the first and the second retry (C-NET-3).
const WAITS: [Duration; 2] = [Duration::from_secs(1), Duration::from_secs(2)];
const NOT_FOUND: u16 = 404;
const BAD_REQUEST: u16 = 400;

/// Where and how one call sends its requests. `function` is the spec id its errors carry.
pub struct Client {
    function: &'static str,
    base_url: String,
    agent: ureq::Agent,
}

/// A 2xx or 404 reply.
pub struct Reply {
    pub not_found: bool,
    pub body: String,
}

/// A 400 that the service sends for the caller's value: `invalid_input`, with the field and the rule
/// (brasilApi.R2). Without one, a 400 is `upstream`.
#[derive(Debug, Clone, Copy)]
pub struct Refusal {
    pub field: &'static str,
    pub rule: &'static str,
}

fn is_web_root(url: &str) -> bool {
    // The path goes at the end of the URL, so a query or a fragment would swallow it.
    !url.contains(['?', '#'])
        && url.parse::<ureq::http::Uri>().is_ok_and(|uri| {
            matches!(uri.scheme_str(), Some("http" | "https"))
                && uri.host().is_some_and(|host| !host.is_empty())
                && uri.authority().is_some_and(has_real_port)
        })
}

/// `Uri` reads a port above 65535 as no port, and the request would go to the default one.
fn has_real_port(authority: &ureq::http::uri::Authority) -> bool {
    authority.port_u16().map_or_else(
        || authority.as_str().rsplit('@').next() == Some(authority.host()),
        |port| port > 0,
    )
}

impl Client {
    /// The client of a call. A timeout of 0, or a base URL that is not an absolute http(s) one, is
    /// `InvalidArgument` (C-NET-2).
    pub fn new(
        function: &'static str,
        default_url: &str,
        options: ClientOptions,
    ) -> Result<Self, ApiError> {
        let ClientOptions {
            base_url,
            timeout,
            user_agent,
        } = options;
        let timeout = timeout.unwrap_or(TIMEOUT);
        if timeout.is_zero() {
            return Err(ApiError::refused(
                ApiErrorKind::InvalidArgument,
                function,
                "timeout",
                "C-NET-2",
                "timeout must be above 0",
            ));
        }
        let base_url = base_url.unwrap_or_else(|| default_url.to_owned());
        if !is_web_root(&base_url) {
            return Err(ApiError::refused(
                ApiErrorKind::InvalidArgument,
                function,
                "baseUrl",
                "C-NET-2",
                "baseUrl must be an absolute http or https URL",
            ));
        }
        let user_agent = user_agent
            .unwrap_or_else(|| concat!("brasil-interface/", env!("CARGO_PKG_VERSION")).to_owned());
        // Anything else could start another header.
        if user_agent.trim_matches(' ').is_empty()
            || !user_agent.bytes().all(|b| matches!(b, b' '..=b'~'))
        {
            return Err(ApiError::refused(
                ApiErrorKind::InvalidArgument,
                function,
                "userAgent",
                "C-NET-2",
                "userAgent must be printable ASCII",
            ));
        }
        let agent = ureq::Agent::config_builder()
            .timeout_global(Some(timeout.min(LONGEST)))
            .user_agent(user_agent)
            .http_status_as_error(false)
            .max_redirects(0)
            .build()
            .into();
        Ok(Self {
            function,
            base_url: base_url.strip_suffix('/').unwrap_or(&base_url).to_owned(),
            agent,
        })
    }

    /// An error of this call.
    pub fn error(&self, kind: ApiErrorKind, message: impl fmt::Display) -> ApiError {
        ApiError::new(kind, self.function, "C-ERR-2", message.to_string())
    }

    /// GET with the C-NET-3 retries. A 400 is `invalid_input` when `refusal` names its rule.
    pub fn get(&self, path: &str, refusal: Option<Refusal>) -> Result<Reply, ApiError> {
        let mut waits = WAITS.into_iter();
        loop {
            let (error, retry) = match self.request(path, refusal) {
                Ok(reply) => return Ok(reply),
                Err(failure) => failure,
            };
            match waits.next().filter(|_| retry) {
                Some(wait) => thread::sleep(wait),
                None => return Err(error),
            }
        }
    }

    /// One request. The flag of a failure says whether another try can help.
    fn request(&self, path: &str, refusal: Option<Refusal>) -> Result<Reply, (ApiError, bool)> {
        let url = format!("{}{path}", self.base_url);
        let mut reply = self.agent.get(url).call().map_err(|e| self.transport(&e))?;
        let status = reply.status().as_u16();
        if status == 429 {
            let header = reply.headers().get("retry-after");
            let retry_after = header.and_then(|v| v.to_str().ok()).and_then(retry_after);
            let error = self.error(ApiErrorKind::RateLimited, "HTTP 429");
            return Err((
                ApiError {
                    retry_after,
                    ..error
                },
                false,
            ));
        }
        if let (BAD_REQUEST, Some(refusal)) = (status, refusal) {
            let error = ApiError::refused(
                ApiErrorKind::InvalidInput,
                self.function,
                refusal.field,
                refusal.rule,
                "HTTP 400",
            );
            return Err((error, false));
        }
        if !(200..300).contains(&status) && status != NOT_FOUND {
            let error = self.error(ApiErrorKind::Upstream, format_args!("HTTP {status}"));
            return Err((error, matches!(status, 502..=504)));
        }
        let body = reply
            .body_mut()
            .read_to_string()
            .map_err(|e| self.transport(&e))?;
        Ok(Reply {
            not_found: status == NOT_FOUND,
            body,
        })
    }

    /// The error of a request that got no reply. The message is fixed: the error text holds the URL.
    fn transport(&self, error: &ureq::Error) -> (ApiError, bool) {
        let (kind, message) = if matches!(error, ureq::Error::Timeout(_)) {
            (ApiErrorKind::Timeout, "timeout")
        } else {
            (ApiErrorKind::Network, "network")
        };
        (self.error(kind, message), true)
    }

    /// The JSON of a body, or `Upstream` when it does not have the expected shape.
    pub fn read<T: DeserializeOwned>(&self, body: &str) -> Result<T, ApiError> {
        serde_json::from_str(body).map_err(|e| {
            let message = format_args!("the reply has an unknown shape: {e}");
            self.error(ApiErrorKind::Upstream, message)
        })
    }

    /// GET, then the body of a 2xx reply. A 404 is `NotFound` under C-ERR-2.
    pub fn get_body(&self, path: &str, refusal: Option<Refusal>) -> Result<String, ApiError> {
        self.get_body_or_404(path, refusal, "C-ERR-2")
    }

    /// As [`Client::get_body`], with a 404 named by `rule` (for example `bcbPtax.R6`).
    pub fn get_body_or_404(
        &self,
        path: &str,
        refusal: Option<Refusal>,
        rule: &'static str,
    ) -> Result<String, ApiError> {
        let reply = self.get(path, refusal)?;
        if reply.not_found {
            return Err(ApiError {
                rule,
                ..self.error(ApiErrorKind::NotFound, "HTTP 404")
            });
        }
        Ok(reply.body)
    }
}

/// How long a `Retry-After` header asks to wait: seconds, or an HTTP date. A date in the past gives
/// 0, and text in neither form gives nothing (C-NET-3).
fn retry_after(header: &str) -> Option<Duration> {
    let text = header.trim_matches([' ', '\t']);
    if text.bytes().all(|b| b.is_ascii_digit()) {
        return text.parse().ok().map(Duration::from_secs);
    }
    let now = SystemTime::UNIX_EPOCH.elapsed().unwrap_or_default();
    let today = i64::try_from(now.as_secs() / 86_400).unwrap_or_default();
    http_date(text, calendar::civil(today).0).map(|until| until.saturating_sub(now))
}

/// An HTTP date in one of the three formats of RFC 9110, section 5.6.7, as time since 1970.
fn http_date(text: &str, this_year: i64) -> Option<Duration> {
    let parts: Vec<&str> = text.split(' ').collect();
    match parts[..] {
        // Sun, 06 Nov 1994 08:49:37 GMT
        [weekday, day, month, year, time, "GMT"] if weekday.ends_with(',') => {
            instant(year, month, day, time)
        }
        // Sunday, 06-Nov-94 08:49:37 GMT
        [weekday, date, time, "GMT"] if weekday.ends_with(',') => {
            let (day, rest) = date.split_once('-')?;
            let (month, year) = rest.split_once('-')?;
            instant(&full_year(year, this_year)?.to_string(), month, day, time)
        }
        // Sun Nov  6 08:49:37 1994, or Sun Nov 16 08:49:37 1994
        [_, month, "", day, time, year] => instant(year, month, &format!("0{day}"), time),
        [_, month, day, time, year] => instant(year, month, day, time),
        _ => None,
    }
}

/// A two-digit year is in this century, or in the last one when that would be more than 50 years
/// ahead (C-NET-3).
fn full_year(year: &str, this_year: i64) -> Option<i64> {
    let two = year.parse::<i64>().ok().filter(|_| year.len() == 2)?;
    let near = this_year - this_year % 100 + two;
    Some(if near > this_year + 50 {
        near - 100
    } else {
        near
    })
}

/// A date and a time of day, as time since 1970.
fn instant(year: &str, month: &str, day: &str, time: &str) -> Option<Duration> {
    const MONTHS: [&str; 12] = [
        "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
    ];
    let month = 1 + MONTHS.iter().position(|m| *m == month)?;
    let day = calendar::parse("yyyy-mm-dd", &format!("{year}-{month:02}-{day}"))?;
    let parts: Vec<&str> = time.split(':').collect();
    let [h, min, s] = parts[..] else {
        return None;
    };
    let part = |s: &str| s.parse::<u64>().ok().filter(|n| *n <= 60);
    let seconds = part(h)? * 3600 + part(min)? * 60 + part(s)?;
    Some(Duration::from_secs(
        u64::try_from(day).ok()? * 86_400 + seconds,
    ))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_longest_timeout_is_a_year() {
        assert_eq!(LONGEST, Duration::from_hours(365 * 24));
    }

    #[test]
    fn retry_after_reads_both_forms() {
        assert_eq!(retry_after("\t 30 "), Some(Duration::from_secs(30)));
        for (text, seconds) in [
            ("Wed, 21 Oct 2015 07:28:05 GMT", 1_445_412_485),
            ("Sun, 06 Nov 1994 08:49:37 GMT", 784_111_777),
            ("Sunday, 06-Nov-94 08:49:37 GMT", 784_111_777),
            ("Sun Nov  6 08:49:37 1994", 784_111_777),
            ("Wed Nov 16 08:49:37 1994", 784_975_777),
        ] {
            let want = Some(Duration::from_secs(seconds));
            assert_eq!(http_date(text, 2026), want, "{text}");
        }
        assert_eq!(
            retry_after("Wed, 21 Oct 2015 07:28:00 GMT"),
            Some(Duration::ZERO)
        );
        let far = retry_after("Fri, 31 Dec 9999 23:59:59 GMT").unwrap();
        assert!(far > Duration::from_hours(24 * 365 * 7000));
    }

    #[test]
    fn a_two_digit_year_is_at_most_50_years_ahead() {
        assert_eq!(full_year("26", 2026), Some(2026));
        assert_eq!(full_year("76", 2026), Some(2076));
        assert_eq!(full_year("77", 2026), Some(1977));
        assert_eq!(full_year("1994", 2026), None);
    }

    #[test]
    fn retry_after_ignores_anything_else() {
        for bad in [
            "soon",
            "",
            "-1",
            "1.5",
            "99999999999999999999",
            "Wed, 21 Oct 2015 07:28:00 UTC",
            "Wed, 21 Out 2015 07:28:00 GMT",
            "Wed, 32 Oct 2015 07:28:00 GMT",
            "Wed, 21 Oct 2015 xx:28:00 GMT",
            "Wed, 21 Oct 2015 07:99:00 GMT",
            "Wed, 21 Oct 2015 07:28:-1 GMT",
            "Wed, 31 Dec 1969 07:28:00 GMT",
            "Wed, 21 Oct 2015 07:28 GMT",
            "Wed 21 Oct 2015 07:28:00 GMT",
            "Sunday 06-Nov-94 08:49:37 GMT",
            "Sunday, 06 08:49:37 GMT",
            "Sunday, 06-Nov 08:49:37 GMT",
            "Sunday, 06-Nov-1994 08:49:37 GMT",
        ] {
            assert_eq!(retry_after(bad), None, "{bad}");
        }
    }

    #[test]
    fn a_two_digit_year_in_the_future_waits_until_then() {
        // Year 2060 is decades away from now, so the wait is long, not 0.
        let wait = retry_after("Sunday, 06-Nov-60 08:49:37 GMT").unwrap();
        assert!(wait > Duration::from_secs(365 * 86_400), "{wait:?}");
    }
}
