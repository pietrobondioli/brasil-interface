//! Text rules that more than one client uses.

use serde_json::value::RawValue;

use crate::http::Client;
use crate::{ApiError, ApiErrorKind};

const UFS: [&str; 27] = [
    "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA", "PB", "PR",
    "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO",
];

/// Whether `text` is exactly `len` ASCII digits (C-NORM-4).
pub fn is_digits(text: &str, len: usize) -> bool {
    text.len() == len && text.bytes().all(|b| b.is_ascii_digit())
}

/// Whether `text` has at most 256 code points, counted before trim (C-NORM-8).
pub fn within_cap(text: &str) -> bool {
    text.chars().count() <= 256
}

/// The canonical UF (C-NORM-9). `str::trim` strips exactly the C-NORM-2 spaces.
pub fn uf_of(function: &'static str, value: &str) -> Result<&'static str, ApiError> {
    let known = UFS
        .into_iter()
        .find(|uf| uf.eq_ignore_ascii_case(value.trim()));
    known.ok_or_else(|| {
        let message = "uf is not one of the 27 codes";
        ApiError::refused(
            ApiErrorKind::InvalidArgument,
            function,
            "uf",
            "C-NORM-9",
            message,
        )
    })
}

/// `-?[0-9]+(\.[0-9]+)?`: a decimal with no exponent.
pub fn is_decimal(s: &str) -> bool {
    let digits = |s: &str| !s.is_empty() && s.bytes().all(|b| b.is_ascii_digit());
    let (whole, fraction) = s.split_once('.').unwrap_or((s, "0"));
    digits(whole.strip_prefix('-').unwrap_or(whole)) && digits(fraction)
}

/// A decimal in short form (`bcbPtax.R4`): `13.50` gives `13.5`, and `13.0` gives `13`.
pub fn short_decimal(text: &str) -> String {
    if !text.contains('.') {
        return text.to_owned();
    }
    let trimmed = text.trim_end_matches('0');
    trimmed.strip_suffix('.').unwrap_or(trimmed).to_owned()
}

/// The number of a reply as a short decimal. Anything else, an exponent included, is `upstream`.
pub fn decimal(client: &Client, raw: &RawValue) -> Result<String, ApiError> {
    if !is_decimal(raw.get()) {
        return Err(client.error(ApiErrorKind::Upstream, "a number is not a decimal"));
    }
    Ok(short_decimal(raw.get()))
}

/// [`decimal`], or none when the reply sends `null`.
pub fn optional_decimal(client: &Client, raw: &RawValue) -> Result<Option<String>, ApiError> {
    if raw.get() == "null" {
        return Ok(None);
    }
    decimal(client, raw).map(Some)
}

/// The number of a reply as a count (`bcbFocus.R3`): a whole number from 0 to 2^53 - 1, from its decimal text, so
/// `118.0` is 118. Anything else is `upstream`.
pub fn whole(client: &Client, raw: &RawValue) -> Result<i64, ApiError> {
    const MAX: i64 = 9_007_199_254_740_991;
    let text = decimal(client, raw)?;
    text.parse::<i64>()
        .ok()
        .filter(|n| text.bytes().all(|b| b.is_ascii_digit()) && *n <= MAX)
        .ok_or_else(|| client.error(ApiErrorKind::Upstream, "a number is not a whole number"))
}

/// [`whole`], or none when the reply sends `null`.
pub fn optional_whole(client: &Client, raw: &RawValue) -> Result<Option<i64>, ApiError> {
    if raw.get() == "null" {
        return Ok(None);
    }
    whole(client, raw).map(Some)
}

/// The text of a reply, or none when the reply sends `null`. Anything else is `upstream`.
pub fn optional_text(client: &Client, raw: &RawValue) -> Result<Option<String>, ApiError> {
    if raw.get() == "null" {
        return Ok(None);
    }
    serde_json::from_str(raw.get())
        .map(Some)
        .map_err(|_| client.error(ApiErrorKind::Upstream, "a text is not text"))
}

#[cfg(test)]
mod tests {
    use serde_json::from_str;

    use super::*;
    use crate::ClientOptions;

    fn client() -> Client {
        Client::new("test.fn", "https://example.com", ClientOptions::default()).unwrap()
    }

    fn raw(text: &str) -> Box<RawValue> {
        from_str(text).unwrap()
    }

    #[test]
    fn decimals_have_digits_on_both_sides() {
        for good in ["0", "-0.42", "10.5"] {
            assert!(is_decimal(good), "{good}");
        }
        for bad in ["", "-", ".5", "1.", "1,5", "+1", "--1", "1.2.3"] {
            assert!(!is_decimal(bad), "{bad}");
        }
    }

    #[test]
    fn counts_are_whole_in_value_from_0_to_2_to_the_53_minus_1() {
        let client = Client::new(
            "bcbFocus.getExpectations",
            "http://localhost",
            ClientOptions::default(),
        )
        .unwrap();
        for (text, want) in [
            ("0", 0),
            ("118", 118),
            ("118.0", 118),
            ("9007199254740991", 9_007_199_254_740_991),
        ] {
            let raw = RawValue::from_string(text.to_owned()).unwrap();
            assert_eq!(whole(&client, &raw).unwrap(), want, "{text}");
        }
        for bad in ["-1", "118.5", "9007199254740992", "1e300", "-0.5"] {
            let raw = RawValue::from_string(bad.to_owned()).unwrap();
            assert!(whole(&client, &raw).is_err(), "{bad}");
        }
    }

    #[test]
    fn short_decimals_lose_trailing_zeros_and_the_point() {
        assert_eq!(short_decimal("13.50"), "13.5");
        assert_eq!(short_decimal("13.0"), "13");
        assert_eq!(short_decimal("100.0"), "100");
        assert_eq!(short_decimal("-0.0"), "-0");
        assert_eq!(short_decimal("4.9931"), "4.9931");
        assert_eq!(short_decimal("7"), "7");
    }

    #[test]
    fn readers_keep_the_text_and_refuse_the_rest() {
        let client = client();
        assert_eq!(decimal(&client, &raw("13.50")).unwrap(), "13.5");
        assert_eq!(
            decimal(&client, &raw("1e-07")).unwrap_err().kind,
            ApiErrorKind::Upstream
        );
        assert_eq!(
            decimal(&client, &raw("\"1\"")).unwrap_err().kind,
            ApiErrorKind::Upstream
        );
        assert_eq!(optional_decimal(&client, &raw("null")).unwrap(), None);
        assert_eq!(
            optional_decimal(&client, &raw("3.0")).unwrap(),
            Some("3".to_owned())
        );
        assert_eq!(whole(&client, &raw("118")).unwrap(), 118);
        assert_eq!(whole(&client, &raw("118.0")).unwrap(), 118);
        assert_eq!(
            whole(&client, &raw("-7")).unwrap_err().kind,
            ApiErrorKind::Upstream
        );
        assert_eq!(
            whole(&client, &raw("\"10\"")).unwrap_err().kind,
            ApiErrorKind::Upstream
        );
        assert_eq!(optional_whole(&client, &raw("null")).unwrap(), None);
        assert_eq!(optional_whole(&client, &raw("5")).unwrap(), Some(5));
        assert_eq!(optional_text(&client, &raw("null")).unwrap(), None);
        assert_eq!(
            optional_text(&client, &raw("\"Taxa\"")).unwrap(),
            Some("Taxa".to_owned())
        );
        assert_eq!(
            optional_text(&client, &raw("5")).unwrap_err().kind,
            ApiErrorKind::Upstream
        );
    }
}
