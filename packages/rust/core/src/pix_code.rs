//! Pix codes: the BR Code payload behind a Pix QR code (`pixCode.R1`-`pixCode.R35`).
//!
//! ```
//! use brasil_interface::pix_code::{self, PixCodeInput};
//! let code = pix_code::build(&PixCodeInput {
//!     amount: Some("10.00".to_owned()),
//!     ..PixCodeInput::new("a@b.com", "Fulano de Tal", "BRASILIA")
//! })
//! .unwrap();
//! assert_eq!(pix_code::get_info(&code).unwrap().txid, "***");
//! ```

use crate::Error;
use crate::error::{bad_check_digit, invalid_argument, invalid_input};
use crate::explain::{Link, Outcome, Recorder, Step, Trace};
use crate::norm::{all_digits, trim};

/// The cap of this domain, instead of the 256 of C-NORM-8 (`pixCode.R1`).
const MAX_CHARS: usize = 512;
const GUI: &str = "br.gov.bcb.pix";
/// The txid of a code with no transaction id (`pixCode.R19`).
const NO_TXID: &str = "***";
/// A template's length has two digits (`pixCode.R16`).
const MAX_TEMPLATE: usize = 99;

/// The fields of a static code, for [`build`].
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct PixCodeInput {
    /// The key of the receiver, 1 to 77 characters.
    pub pix_key: String,
    /// The receiver's name, 1 to 25 characters.
    pub merchant_name: String,
    /// The receiver's city, 1 to 15 characters.
    pub merchant_city: String,
    /// The amount, such as `10.50`. Without it the payer chooses.
    pub amount: Option<String>,
    /// The transaction id, 1 to 25 letters and digits. `None` writes `***`.
    pub txid: Option<String>,
    /// A text for the payer, 1 to 72 characters.
    pub description: Option<String>,
}

impl PixCodeInput {
    /// The three required fields; the optional ones are `None`.
    #[must_use]
    pub fn new(
        pix_key: impl Into<String>,
        merchant_name: impl Into<String>,
        merchant_city: impl Into<String>,
    ) -> Self {
        Self {
            pix_key: pix_key.into(),
            merchant_name: merchant_name.into(),
            merchant_city: merchant_city.into(),
            amount: None,
            txid: None,
            description: None,
        }
    }
}

/// What [`get_info`] reads from a code.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct PixCodeInfo {
    /// The key, in a static code.
    pub pix_key: Option<String>,
    /// The address of the charge, in a dynamic code.
    pub url: Option<String>,
    /// The text for the payer.
    pub description: Option<String>,
    /// The amount, as the payload writes it.
    pub amount: Option<String>,
    /// The transaction id; `***` means none.
    pub txid: String,
    /// The receiver's name.
    pub merchant_name: String,
    /// The receiver's city.
    pub merchant_city: String,
}

/// CRC-16/CCITT-FALSE: polynomial 0x1021, start 0xFFFF, no reflection (`pixCode.R9`).
fn crc16(text: &str, t: &mut impl Trace) -> String {
    let links = (1..)
        .zip(text.bytes())
        .scan(0xFFFF, |crc: &mut u16, (position, byte)| {
            *crc ^= u16::from(byte) << 8;
            for _ in 0..8 {
                let carry = *crc & 0x8000 != 0;
                *crc <<= 1;
                if carry {
                    *crc ^= 0x1021;
                }
            }
            Some(Link {
                position: Some(position),
                value: byte.into(),
                after: (*crc).into(),
            })
        });
    let crc = links.clone().last().map_or(0xFFFF, |link| link.after);
    t.step(|| Step::Crc {
        rule: "pixCode.R9",
        links: links.collect(),
    });
    format!("{crc:04X}")
}

fn printable(s: &str) -> bool {
    s.bytes().all(|b| (b' '..=b'~').contains(&b))
}

/// `min` to `max` printable ASCII characters.
fn text(s: &str, max: usize) -> bool {
    (1..=max).contains(&s.len()) && printable(s)
}

/// An amount: no sign, no leading zero but `0`, at most two decimals (`pixCode.R21`, `R22`).
fn is_amount(s: &str) -> bool {
    let (whole, cents) = s.split_once('.').unwrap_or((s, "00"));
    let whole_ok = whole == "0" || (matches!(whole.len(), 1..=10) && !whole.starts_with('0'));
    whole_ok && all_digits(whole) && matches!(cents.len(), 1 | 2) && all_digits(cents)
}

/// A `scheme://` prefix, whatever the scheme (`pixCode.R17`).
fn has_scheme(url: &str) -> bool {
    url.split_once("://").is_some_and(|(scheme, _)| {
        scheme.starts_with(|c: char| c.is_ascii_alphabetic())
            && scheme
                .bytes()
                .all(|b| b.is_ascii_alphanumeric() || b"+.-".contains(&b))
    })
}

/// One field: ID, two-digit length, value (`pixCode.R3`).
fn tlv(id: &str, value: &str) -> String {
    format!("{id}{:02}{value}", value.len())
}

/// The fields of a payload or a template, in order.
struct Fields<'a>(Vec<(&'a str, &'a str)>);

impl<'a> Fields<'a> {
    /// `None` on a bad layout or a repeated ID (`pixCode.R3`, `R5`, `R35`). `text` is ASCII.
    fn read(mut text: &'a str) -> Option<Self> {
        let mut fields = Self(Vec::new());
        while !text.is_empty() {
            let (head, rest) = text.split_at_checked(4).filter(|(h, _)| all_digits(h))?;
            let (id, length) = head.split_at(2);
            let (value, rest) = rest.split_at_checked(length.parse().unwrap_or_default())?;
            if fields.get(id).is_some() {
                return None;
            }
            fields.0.push((id, value));
            text = rest;
        }
        Some(fields)
    }

    fn get(&self, id: &str) -> Option<&'a str> {
        self.0.iter().find(|(i, _)| *i == id).map(|(_, v)| *v)
    }

    /// Whether a field is there and `rule` holds.
    fn has(&self, id: &str, rule: impl Fn(&str) -> bool) -> bool {
        self.get(id).is_some_and(rule)
    }

    /// Whether a field is absent, or `rule` holds.
    fn may(&self, id: &str, rule: impl Fn(&str) -> bool) -> bool {
        self.get(id).is_none_or(rule)
    }
}

/// The one Pix template among fields 26 to 51, each of which needs a GUI (`pixCode.R11`, `R12`).
fn pix_template<'a>(root: &Fields<'a>) -> Option<Fields<'a>> {
    let mut pix = None;
    for (_, value) in root.0.iter().filter(|(id, _)| ("26"..="51").contains(id)) {
        let template = Fields::read(value)?;
        if template.get("00")?.eq_ignore_ascii_case(GUI) && pix.replace(template).is_some() {
            return None;
        }
    }
    pix
}

/// Reads a payload: its fields, and whether the CRC matches. `None` when any shape rule fails,
/// which is every rule but the CRC (`pixCode.R30`).
fn read(value: &str, t: &mut impl Trace) -> Option<(PixCodeInfo, bool)> {
    let payload = Some(trim(value)).filter(|s| s.len() <= MAX_CHARS && printable(s))?;
    let root = Fields::read(payload)?;
    let (body, crc) = payload.split_at(payload.len().saturating_sub(4));
    let is_hex = |c: &str| {
        c.len() == 4
            && c.bytes()
                .all(|b| b.is_ascii_digit() || (b'A'..=b'F').contains(&b))
    };
    let shape_ok = root.0.last().is_some_and(|(id, _)| *id == "63")
        && root.has("63", is_hex)
        && root.has("00", |v| v == "01")
        && root.may("01", |v| v.len() == 2)
        && root.has("52", |v| v.len() == 4 && all_digits(v))
        && root.has("53", |v| v == "986")
        && root.may("54", is_amount)
        && root.has("58", |v| v == "BR")
        && root.may("61", |v| !v.is_empty())
        && root.has("62", |v| v.len() <= 29);
    let name = root.get("59").filter(|v| text(v, 25))?;
    let city = root.get("60").filter(|v| text(v, 15))?;
    let txid = Fields::read(root.get("62")?)?
        .get("05")
        .filter(|v| !v.is_empty())?;
    let pix = pix_template(&root)?;
    let (key, url) = (pix.get("01"), pix.get("25"));
    let pix_ok = key.or(url).is_some()
        && pix.may("01", |v| text(v, 77))
        && pix.may("02", |v| text(v, 72))
        && pix.may("25", |v| text(v, 77) && !has_scheme(v));
    let info = PixCodeInfo {
        pix_key: key.map(str::to_owned),
        url: url.map(str::to_owned),
        description: pix.get("02").map(str::to_owned),
        amount: root.get("54").map(str::to_owned),
        txid: txid.to_owned(),
        merchant_name: name.to_owned(),
        merchant_city: city.to_owned(),
    };
    (shape_ok && pix_ok).then(|| {
        let expected = crc16(body, t);
        let ok = expected == crc;
        let at = body.len() + 1..=payload.len();
        (info, t.digit("pixCode.R9", at, [expected], ok))
    })
}

/// The steps of `isValid`, for `brasili explain`.
pub(crate) fn explain(value: &str, t: &mut Recorder) -> Outcome {
    let (_, ok) = read(value, t).ok_or_else(|| invalid_input("pixCode.explain", "pixCode.R3"))?;
    Ok((trim(value).to_owned(), ok))
}

/// Whether `value` is a Pix code with the right CRC (`pixCode.R1`-`R29`). Never fails.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    read(value, &mut ()).is_some_and(|(_, crc_ok)| crc_ok)
}

/// The fields of a Pix code.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is not a Pix code; [`ErrorKind::InvalidCheckDigit`](crate::ErrorKind::InvalidCheckDigit) when only
/// the CRC is wrong.
pub fn get_info(value: &str) -> Result<PixCodeInfo, Error> {
    const FUNCTION: &str = "pixCode.getInfo";
    let (info, crc_ok) =
        read(value, &mut ()).ok_or_else(|| invalid_input(FUNCTION, "pixCode.R3"))?;
    if crc_ok {
        Ok(info)
    } else {
        Err(bad_check_digit(FUNCTION, "pixCode.R30"))
    }
}

/// The payload of a static code (`pixCode.R31`, `R32`). Nothing is trimmed, cut or changed.
///
/// # Errors
///
/// [`ErrorKind::InvalidArgument`](crate::ErrorKind::InvalidArgument) when a field is outside its rule (`pixCode.R34`).
pub fn build(fields: &PixCodeInput) -> Result<String, Error> {
    const FUNCTION: &str = "pixCode.build";
    let (key, name, city) = (
        &fields.pix_key,
        &fields.merchant_name,
        &fields.merchant_city,
    );
    let txid = fields.txid.as_deref().unwrap_or(NO_TXID);
    let is_txid = |t: &str| {
        t == NO_TXID || (matches!(t.len(), 1..=25) && t.bytes().all(|b| b.is_ascii_alphanumeric()))
    };
    let mut pix = tlv("00", GUI) + &tlv("01", key);
    if let Some(description) = &fields.description {
        pix += &tlv("02", description);
    }
    let checks = [
        (text(key, 77) && !key.contains(' '), "pixKey", "bad pixKey"),
        (text(name, 25), "merchantName", "bad merchantName"),
        (text(city, 15), "merchantCity", "bad merchantCity"),
        (
            fields.amount.as_deref().is_none_or(is_amount),
            "amount",
            "bad amount",
        ),
        (is_txid(txid), "txid", "bad txid"),
        (
            fields.description.as_deref().is_none_or(|d| text(d, 72)),
            "description",
            "bad description",
        ),
        (
            pix.len() <= MAX_TEMPLATE,
            "description",
            "pixKey and description are too long together",
        ),
    ];
    if let Some((_, field, message)) = checks.into_iter().find(|(ok, ..)| !ok) {
        return Err(invalid_argument(FUNCTION, field, "pixCode.R34", message));
    }
    let amount = fields.amount.as_deref().map(|a| tlv("54", a));
    let body = [
        tlv("00", "01"),
        tlv("26", &pix),
        tlv("52", "0000"),
        tlv("53", "986"),
        amount.unwrap_or_default(),
        tlv("58", "BR"),
        tlv("59", name),
        tlv("60", city),
        tlv("62", &tlv("05", txid)),
        "6304".to_owned(),
    ]
    .concat();
    let crc = crc16(&body, &mut ());
    Ok(body + &crc)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn crc_check_value() {
        assert_eq!(crc16("123456789", &mut ()), "29B1");
    }

    #[test]
    fn what_build_writes_get_info_reads() {
        let input = PixCodeInput {
            amount: Some("0.5".to_owned()),
            txid: Some("A1".to_owned()),
            description: Some("Conta 12".to_owned()),
            ..PixCodeInput::new("+5561912345678", "Fulano de Tal", "BRASILIA")
        };
        let code = build(&input).unwrap();
        assert!(is_valid(&code));
        let info = get_info(&code).unwrap();
        assert_eq!(info.pix_key.as_ref(), Some(&input.pix_key));
        assert_eq!((info.amount, info.url), (input.amount, None));
        assert_eq!(info.txid, "A1");
        let wrong_crc = format!("{}0000", code.get(..code.len() - 4).unwrap());
        assert_eq!(
            get_info(&wrong_crc),
            Err(bad_check_digit("pixCode.getInfo", "pixCode.R30"))
        );
    }

    #[test]
    fn only_a_real_scheme_counts_as_one() {
        for url in ["https://a", "FTP://a", "a+b.c-1://a"] {
            assert!(has_scheme(url), "{url}");
        }
        for url in ["a.com/x", "1a://b", "://b", "a/b://c"] {
            assert!(!has_scheme(url), "{url}");
        }
    }
}
