//! Pix keys: phone, e-mail, CPF, CNPJ and random key formats (`pixKey.R1`-`pixKey.R9`). The format
//! only, not the DICT registration. A CPF or CNPJ key has its check digits checked here (DEC-303).
//!
//! ```
//! use brasil_interface::pix_key;
//! assert_eq!(pix_key::get_info("pix@bcb.gov.br").unwrap().r#type, "email");
//! ```

use crate::check::digits;
use crate::error::invalid_input;
use crate::explain::{Outcome, Recorder, Trace};
use crate::generated_pix_key_area_codes::PIX_KEY_AREA_CODES;
use crate::norm::{bounded, trim};
use crate::{Error, cnpj, cpf};

/// The type of a valid key: `phone`, `email`, `cpf`, `cnpj` or `random`.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct PixKeyInfo {
    /// The key type.
    pub r#type: String,
}

/// Longest e-mail key (`pixKey.R3`).
const EMAIL_MAX: usize = 77;
const CPF_LEN: usize = 11;
const CNPJ_LEN: usize = 14;
const RANDOM_LEN: usize = 36;

/// The steps of `isValid`, for `brasili explain`. Only CPF and CNPJ keys have check digits.
pub(crate) fn explain(value: &str, t: &mut Recorder) -> Outcome {
    let read = reading(value, t);
    match read {
        // A wrong rule with no step reported is a wrong shape.
        Err(rule) if t.checks.is_empty() => Err(invalid_input("pixKey.explain", rule)),
        _ => Ok((trim(value).to_owned(), read.is_ok())),
    }
}

/// Whether the value is a Pix key of one of the five types. Never fails.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    reading(value, &mut ()).is_ok()
}

/// The type of a key that is valid by format.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) for any other value, with the rule
/// it fails (`pixKey.R1`-`R6`, `R9`).
pub fn get_info(value: &str) -> Result<PixKeyInfo, Error> {
    match reading(value, &mut ()) {
        Ok(kind) => Ok(PixKeyInfo {
            r#type: kind.to_string(),
        }),
        Err(rule) => Err(invalid_input("pixKey.getInfo", rule)),
    }
}

/// The type of a value that passes its format, or the rule it fails.
fn reading(value: &str, t: &mut impl Trace) -> Result<&'static str, &'static str> {
    let s = bounded(value).ok_or("pixKey.R1")?;
    if s.starts_with('+') {
        // pixKey.R2: the DDD must be one of the 67 codes of the table (strict mode, DEC-65).
        let ddd = s.get(3..5).unwrap_or_default();
        return if phone_ok(s) && PIX_KEY_AREA_CODES.contains(&ddd) {
            Ok("phone")
        } else {
            Err("pixKey.R2")
        };
    }
    if s.contains('@') {
        return email(s);
    }
    match s.chars().count() {
        CPF_LEN if cpf_ok(s, t) => Ok("cpf"),
        CPF_LEN => Err("pixKey.R4"),
        CNPJ_LEN if cnpj_ok(s, t) => Ok("cnpj"),
        CNPJ_LEN => Err("pixKey.R5"),
        RANDOM_LEN if random_ok(s) => Ok("random"),
        RANDOM_LEN => Err("pixKey.R6"),
        _ => Err("pixKey.R1"),
    }
}

/// `+55`, two digits from 1 to 9, a 9, then eight digits (`pixKey.R2`).
fn phone_ok(s: &str) -> bool {
    s.len() == 14
        && s.starts_with("+55")
        && s.get(3..5)
            .is_some_and(|ddd| ddd.bytes().all(|b| (b'1'..=b'9').contains(&b)))
        && s.get(5..6) == Some("9")
        && s.get(6..)
            .is_some_and(|rest| rest.bytes().all(|b| b.is_ascii_digit()))
}

/// A key with one `@`, printable ASCII without spaces, and at most 77 characters (`pixKey.R3`,
/// `R9`). DEC-304.
fn email(s: &str) -> Result<&'static str, &'static str> {
    let parts: Vec<&str> = s.split('@').collect();
    if parts.len() != 2 || parts.iter().any(|part| part.is_empty()) {
        return Err("pixKey.R9");
    }
    if s.bytes().all(|b| (0x21..=0x7E).contains(&b)) && s.len() <= EMAIL_MAX {
        Ok("email")
    } else {
        Err("pixKey.R3")
    }
}

/// Eleven digits that are a valid CPF (`pixKey.R4`).
fn cpf_ok(s: &str, t: &mut impl Trace) -> bool {
    s.bytes().all(|b| b.is_ascii_digit()) && {
        let ok = cpf::holds(&digits(s), t);
        t.rule("pixKey.R4", "a key of 11 digits is a valid CPF", ok)
    }
}

/// Fourteen characters `0-9` and `A-Z`, with the two check digits of a CNPJ (`pixKey.R5`). DEC-303.
fn cnpj_ok(s: &str, t: &mut impl Trace) -> bool {
    s.bytes()
        .all(|b| b.is_ascii_digit() || b.is_ascii_uppercase())
        && {
            let ok = cnpj::wrong_digit_rule(s, t).is_none();
            t.rule(
                "pixKey.R5",
                "a key of 14 digits or capital letters is a valid CNPJ",
                ok,
            )
        }
}

/// The 8-4-4-4-12 form of a random key, lower-case hex (`pixKey.R6`).
fn random_ok(s: &str) -> bool {
    s.bytes().enumerate().all(|(i, b)| match i {
        8 | 13 | 18 | 23 => b == b'-',
        _ => b.is_ascii_digit() || (b'a'..=b'f').contains(&b),
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::ErrorKind;

    #[test]
    fn accepts_a_key_of_each_type() {
        for value in [
            "+5511987654321",
            "pix@example.com",
            "52998224725",
            "11222333000181",
            "123e4567-e89b-12d3-a456-426614174000",
        ] {
            assert!(is_valid(value), "{value}");
        }
    }

    #[test]
    fn names_the_rule_of_a_wrong_value() {
        for (value, rule) in [
            ("a@b@c", "pixKey.R9"),
            ("52998224726", "pixKey.R4"),
            ("+5501987654321", "pixKey.R2"),
            ("1122233300018a", "pixKey.R5"),
            ("abc", "pixKey.R1"),
        ] {
            let err = get_info(value).expect_err(value);
            assert_eq!(err.kind, ErrorKind::InvalidInput);
            assert_eq!(err.rule, rule);
        }
    }

    #[test]
    fn explain_refuses_a_bad_shape_but_reports_a_bad_check_digit() {
        assert!(explain("abc", &mut Recorder::default()).is_err());
        let mut recorder = Recorder::default();
        let (_, ok) = explain("52998224726", &mut recorder).unwrap();
        assert!(!ok);
        assert_ne!(recorder.checks.len(), 0);
    }

    #[test]
    fn a_cap_of_256_code_points_counts_characters_not_bytes() {
        // 256 code points, 746 bytes: the value is valid once its U+3000 spaces are trimmed (pixKey.isValid.0039).
        let value = format!("52998224725{}", "\u{3000}".repeat(245));
        assert!(is_valid(&value));
    }
}
