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
    /// The key of the receiver, 1 to 77 characters. `None` is `pixCode.R34`.
    pub pix_key: Option<String>,
    /// The receiver's name, 1 to 25 characters. `None` is `pixCode.R34`.
    pub merchant_name: Option<String>,
    /// The receiver's city, 1 to 15 characters. `None` is `pixCode.R34`.
    pub merchant_city: Option<String>,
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
            pix_key: Some(pix_key.into()),
            merchant_name: Some(merchant_name.into()),
            merchant_city: Some(merchant_city.into()),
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

/// `1` to `max` printable ASCII characters (`pixCode.R14`, `R15`, `R24`, `R25`).
fn text(s: &str, max: usize) -> bool {
    (1..=max).contains(&s.len()) && printable(s)
}

/// An amount: no sign, no leading zero but `0`, at most two decimals (`pixCode.R21`, `R22`).
fn is_amount(s: &str) -> bool {
    let (whole, cents) = s.split_once('.').unwrap_or((s, "00"));
    let whole_ok = whole == "0" || (matches!(whole.len(), 1..=10) && !whole.starts_with('0'));
    whole_ok && all_digits(whole) && matches!(cents.len(), 1 | 2) && all_digits(cents)
}

/// An amount as written, with an optional sign and any digits, for `pixCode.R22`.
fn written(s: &str) -> bool {
    let body = s.strip_prefix(['+', '-']).unwrap_or(s);
    let (whole, frac) = body.split_once('.').unwrap_or((body, "0"));
    !whole.is_empty() && all_digits(whole) && !frac.is_empty() && all_digits(frac)
}

/// The rule a `build` amount breaks: the number (`pixCode.R22`) or the form (`pixCode.R21`).
fn amount_rule(amount: &str) -> Option<&'static str> {
    if is_amount(amount) {
        None
    } else if amount.len() <= 13 && written(amount) {
        Some("pixCode.R22")
    } else {
        Some("pixCode.R21")
    }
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

/// The fields of a payload or a template, in order; `None` on a bad layout (`pixCode.R3`). The text
/// is printable ASCII, checked first (`pixCode.R2`).
type Fields<'a> = Vec<(&'a str, &'a str)>;

fn fields_of(mut text: &str) -> Option<Fields<'_>> {
    let mut fields = Vec::new();
    while !text.is_empty() {
        let (head, rest) = text.split_at_checked(4).filter(|(h, _)| all_digits(h))?;
        // `all_digits` checked the four characters, so the length parses.
        let (id, length) = head.split_at(2);
        let (value, rest) = rest.split_at_checked(length.parse().unwrap_or(0))?;
        fields.push((id, value));
        text = rest;
    }
    Some(fields)
}

/// The value of `id` as a map built from the fields keeps it: the last one.
fn value_of<'a>(fields: &[(&str, &'a str)], id: &str) -> Option<&'a str> {
    fields.iter().rev().find(|(i, _)| *i == id).map(|(_, v)| *v)
}

/// Whether an ID is in the fields more than once (`pixCode.R5`, `R35`).
fn repeats(fields: &[(&str, &str)]) -> bool {
    fields
        .iter()
        .enumerate()
        .any(|(n, (id, _))| fields.iter().take(n).any(|(i, _)| i == id))
}

fn is_crc_hex(c: &str) -> bool {
    c.len() == 4 && c.bytes().all(|b| b.is_ascii_hexdigit())
}

/// The root fields, the CRC last and in capitals (`pixCode.R5` to `R10`).
fn root_rule(root: &[(&str, &str)], sub: &[(&str, &str)]) -> Option<&'static str> {
    const REQUIRED: [&str; 8] = ["00", "52", "53", "58", "59", "60", "62", "63"];
    let crc = value_of(root, "63").unwrap_or_default();
    if repeats(root) {
        Some("pixCode.R5")
    } else if value_of(root, "00").unwrap_or("01") != "01" {
        Some("pixCode.R6")
    } else if REQUIRED.iter().any(|id| value_of(root, id).is_none())
        || value_of(sub, "05").is_none()
    {
        Some("pixCode.R7")
    } else if root.last().is_none_or(|(id, _)| *id != "63") {
        Some("pixCode.R8")
    } else if !is_crc_hex(crc) {
        Some("pixCode.R9")
    } else if crc != crc.to_ascii_uppercase() {
        Some("pixCode.R10")
    } else {
        None
    }
}

/// The one Pix template: a GUI, no more and no fewer, with a key or a URL (`pixCode.R11`-`R13`).
fn pix_of<'a>(templates: &[Fields<'a>]) -> Result<Fields<'a>, &'static str> {
    let pix: Vec<&Fields<'a>> = templates
        .iter()
        .filter(|t| {
            value_of(t, "00")
                .unwrap_or_default()
                .eq_ignore_ascii_case(GUI)
        })
        .collect();
    let Some(&first) = pix.first() else {
        return Err("pixCode.R11");
    };
    if templates.iter().any(|t| value_of(t, "00").is_none()) {
        Err("pixCode.R11")
    } else if pix.len() > 1 {
        Err("pixCode.R12")
    } else if value_of(first, "01").is_none() && value_of(first, "25").is_none() {
        Err("pixCode.R13")
    } else {
        Ok(first.clone())
    }
}

/// The key, the description and the URL of the Pix template (`pixCode.R14`, `R15`, `R17`).
fn pix_values_rule(pix: &[(&str, &str)]) -> Result<(), &'static str> {
    if !value_of(pix, "01").is_none_or(|v| text(v, 77)) {
        Err("pixCode.R14")
    } else if !value_of(pix, "02").is_none_or(|v| text(v, 72)) {
        Err("pixCode.R15")
    } else if !value_of(pix, "25").is_none_or(|v| text(v, 77) && !has_scheme(v)) {
        Err("pixCode.R17")
    } else {
        Ok(())
    }
}

/// The amount, the txid, the merchant and the reference of the root (`pixCode.R18`, `R21` to `R27`).
fn root_values_rule(root: &[(&str, &str)], sub: &[(&str, &str)]) -> Result<(), &'static str> {
    let txid = value_of(sub, "05").unwrap_or_default();
    if txid.is_empty() || value_of(root, "62").unwrap_or_default().len() > 29 {
        return Err("pixCode.R18");
    }
    if let Some(rule) = value_of(root, "54").and_then(amount_rule) {
        return Err(rule);
    }
    let wrong = |id: &str, ok: fn(&str) -> bool| value_of(root, id).is_some_and(|v| !ok(v));
    let broken = [
        (
            wrong("52", |v| v.len() == 4 && all_digits(v)),
            "pixCode.R23",
        ),
        (wrong("53", |v| v == "986"), "pixCode.R23"),
        (wrong("58", |v| v == "BR"), "pixCode.R23"),
        (wrong("59", |v| text(v, 25)), "pixCode.R24"),
        (wrong("60", |v| text(v, 15)), "pixCode.R25"),
        (wrong("61", |v| !v.is_empty()), "pixCode.R26"),
        (wrong("01", |v| v.len() == 2), "pixCode.R27"),
    ];
    let first = broken.into_iter().find(|(is_wrong, _)| *is_wrong);
    first.map_or(Ok(()), |(_, rule)| Err(rule))
}

/// What a payload says, or the first rule of its shape that it breaks (`pixCode.R1` to `R35`).
/// The CRC is not checked here.
fn read(value: &str) -> Result<PixCodeInfo, &'static str> {
    let payload = trim(value);
    if payload.chars().count() > MAX_CHARS {
        return Err("pixCode.R1");
    }
    if !printable(payload) {
        return Err("pixCode.R2");
    }
    let root = fields_of(payload).ok_or("pixCode.R3")?;
    let mut nested: Vec<(&str, Fields)> = Vec::new();
    for (id, value) in &root {
        if ("26"..="51").contains(id) || *id == "62" {
            nested.push((id, fields_of(value).ok_or("pixCode.R4")?));
        }
    }
    let sub = nested
        .iter()
        .rev()
        .find(|(id, _)| *id == "62")
        .map_or(Vec::new(), |(_, t)| t.clone());
    let templates: Vec<Fields> = nested
        .iter()
        .filter(|(id, _)| *id != "62")
        .map(|(_, t)| t.clone())
        .collect();
    if let Some(rule) = root_rule(&root, &sub) {
        return Err(rule);
    }
    let pix = pix_of(&templates)?;
    pix_values_rule(&pix)?;
    root_values_rule(&root, &sub)?;
    if repeats(&sub) || templates.iter().any(|t| repeats(t)) {
        return Err("pixCode.R35");
    }
    let root_value = |id: &str| value_of(&root, id).unwrap_or_default().to_owned();
    Ok(PixCodeInfo {
        pix_key: value_of(&pix, "01").map(str::to_owned),
        url: value_of(&pix, "25").map(str::to_owned),
        description: value_of(&pix, "02").map(str::to_owned),
        amount: value_of(&root, "54").map(str::to_owned),
        txid: value_of(&sub, "05").unwrap_or_default().to_owned(),
        merchant_name: root_value("59"),
        merchant_city: root_value("60"),
    })
}

/// Whether the last four characters are the CRC of the rest (`pixCode.R9`). Call after [`read`].
fn crc_ok(value: &str, t: &mut impl Trace) -> bool {
    let payload = trim(value);
    let (body, crc) = payload.split_at(payload.len().saturating_sub(4));
    let expected = crc16(body, t);
    let ok = expected == crc;
    t.digit("pixCode.R9", body.len() + 1..=payload.len(), [expected], ok)
}

/// The steps of `isValid`, for `brasili explain`.
pub(crate) fn explain(value: &str, t: &mut Recorder) -> Outcome {
    read(value).map_err(|rule| invalid_input("pixCode.explain", rule))?;
    Ok((trim(value).to_owned(), crc_ok(value, t)))
}

/// Whether `value` is a Pix code with the right CRC (`pixCode.R1`-`R29`). Never fails.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    read(value).is_ok() && crc_ok(value, &mut ())
}

/// The fields of a Pix code.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is not a Pix code; [`ErrorKind::InvalidCheckDigit`](crate::ErrorKind::InvalidCheckDigit) when only
/// the CRC is wrong (`pixCode.R9`).
pub fn get_info(value: &str) -> Result<PixCodeInfo, Error> {
    const FUNCTION: &str = "pixCode.getInfo";
    let info = read(value).map_err(|rule| invalid_input(FUNCTION, rule))?;
    if crc_ok(value, &mut ()) {
        Ok(info)
    } else {
        Err(bad_check_digit(FUNCTION, "pixCode.R9"))
    }
}

/// The rule a printed field of `build` breaks: a character that is not printable (`pixCode.R2`),
/// or a length outside `1` to `max`.
fn printed(value: &str, max: usize, rule: &'static str) -> Option<&'static str> {
    if !printable(value) {
        Some("pixCode.R2")
    } else if text(value, max) {
        None
    } else {
        Some(rule)
    }
}

/// The payload of a static code (`pixCode.R31`, `R32`). Nothing is trimmed, cut or changed.
///
/// # Errors
///
/// [`ErrorKind::InvalidArgument`](crate::ErrorKind::InvalidArgument) when a field is outside its rule
/// (`pixCode.R2`, `R15`, `R16`, `R20` to `R22`, `R24`, `R25`, `R33`).
pub fn build(fields: &PixCodeInput) -> Result<String, Error> {
    const FUNCTION: &str = "pixCode.build";
    let txid = fields.txid.as_deref().unwrap_or(NO_TXID);
    let is_txid = |t: &str| {
        t == NO_TXID || (matches!(t.len(), 1..=25) && t.bytes().all(|b| b.is_ascii_alphanumeric()))
    };
    let key_ok =
        |k: &str| matches!(k.len(), 1..=77) && k.bytes().all(|b| (b'!'..=b'~').contains(&b));
    let rules = [
        (
            "pixKey",
            fields.pix_key.as_deref().map_or(Some("pixCode.R34"), |k| {
                (!key_ok(k)).then_some("pixCode.R33")
            }),
        ),
        (
            "merchantName",
            fields
                .merchant_name
                .as_deref()
                .map_or(Some("pixCode.R34"), |n| printed(n, 25, "pixCode.R24")),
        ),
        (
            "merchantCity",
            fields
                .merchant_city
                .as_deref()
                .map_or(Some("pixCode.R34"), |c| printed(c, 15, "pixCode.R25")),
        ),
        ("amount", fields.amount.as_deref().and_then(amount_rule)),
        ("txid", (!is_txid(txid)).then_some("pixCode.R20")),
        (
            "description",
            fields
                .description
                .as_deref()
                .and_then(|d| printed(d, 72, "pixCode.R15")),
        ),
    ];
    if let Some((field, rule)) = rules
        .into_iter()
        .find_map(|(field, rule)| rule.map(|rule| (field, rule)))
    {
        return Err(invalid_argument(
            FUNCTION,
            field,
            rule,
            "a field is outside its rule",
        ));
    }
    let mut pix = tlv("00", GUI) + &tlv("01", fields.pix_key.as_deref().unwrap_or_default());
    if let Some(description) = &fields.description {
        pix += &tlv("02", description);
    }
    if pix.len() > MAX_TEMPLATE {
        return Err(invalid_argument(
            FUNCTION,
            "description",
            "pixCode.R16",
            "the key and the description are too long together",
        ));
    }
    let amount = fields.amount.as_deref().map(|a| tlv("54", a));
    let body = [
        tlv("00", "01"),
        tlv("26", &pix),
        tlv("52", "0000"),
        tlv("53", "986"),
        amount.unwrap_or_default(),
        tlv("58", "BR"),
        tlv("59", fields.merchant_name.as_deref().unwrap_or_default()),
        tlv("60", fields.merchant_city.as_deref().unwrap_or_default()),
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
        assert_eq!(info.pix_key.as_ref(), input.pix_key.as_ref());
        assert_eq!((info.amount, info.url), (input.amount, None));
        assert_eq!(info.txid, "A1");
        let wrong_crc = format!("{}0000", code.get(..code.len() - 4).unwrap());
        assert_eq!(
            get_info(&wrong_crc),
            Err(bad_check_digit("pixCode.getInfo", "pixCode.R9"))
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
