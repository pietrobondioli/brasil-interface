//! Boletos: barcodes and payment lines, bancario and arrecadacao (`boleto.R1`-`boleto.R23`).
//!
//! ```
//! use brasil_interface::boleto;
//! let info = boleto::get_info("00190.50095 40144.816069 06809.350314 3 37370000000100").unwrap();
//! assert_eq!(info.r#type, "bancario");
//! assert_eq!(info.amount.as_deref(), Some("1.00"));
//! ```

use std::ops::Range;

use crate::Error;
use crate::calendar::{day, iso_date, parse as parse_day};
use crate::check::{cyclic_sum, digit_is, digits, mod10, mod11_cyclic, remainder, text};
use crate::error::{bad_check_digit, invalid_argument, invalid_input, unsupported};
use crate::explain::{Outcome, Recorder, Trace};
use crate::norm::{Shape, Steps, canonical, mask};
use crate::random;

const SHAPE: Shape = Shape {
    separators: &['.', '-', ' '],
    alnum: false,
    lengths: &[BARCODE, BANK_LINE, SLIP_LINE],
    rule: "boleto.R1",
    steps: Some(Steps {
        symbol: "boleto.R2",
        alphabet: "boleto.R2",
        length: "boleto.R1",
    }),
};
const BARCODE: usize = 44;
/// The length of a payment line: bancario, and arrecadacao.
const BANK_LINE: usize = 47;
const SLIP_LINE: usize = 48;

/// Factor 0 (`boleto.R13`).
const BASE: i64 = day(1997, 10, 7);
/// The day the factor went back to 1000 (`boleto.R19`).
const RESTART: i64 = day(2025, 2, 22);
/// Days until a factor repeats.
const CYCLE: i64 = 9000;
/// The first digit of a bancario barcode: not 8, which starts an arrecadacao (`boleto.R26`), and not 9,
/// so the bank is never 988, which `get_info` refuses (`boleto.R17`).
const BANK_FIRST: [char; 8] = ['0', '1', '2', '3', '4', '5', '6', '7'];

/// Options for [`get_info_with`].
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct GetInfoOptions {
    /// An ISO date near the due date, such as the day the boleto was issued. The factor of the due
    /// date repeats every 9000 days, and this says which cycle it is in.
    pub as_of: Option<String>,
}

/// The fields of a boleto. Which ones are there depends on `type`.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct BoletoInfo {
    /// `bancario` or `arrecadacao`.
    pub r#type: String,
    /// Bancario: the three digits of the bank.
    pub bank_code: Option<String>,
    /// Bancario: the currency digit; 9 is the real.
    pub currency: Option<String>,
    /// Bancario: the due date (ISO), when the barcode has one.
    pub due_date: Option<String>,
    /// The amount, such as `10.50`.
    pub amount: Option<String>,
    /// The digits each bank or company uses as it likes.
    pub free_field: String,
    /// Arrecadacao: the segment digit.
    pub segment: Option<String>,
    /// Arrecadacao: the digit that says what the value is.
    pub value_type: Option<String>,
    /// Arrecadacao: the value digits, when they are not an amount in reais.
    pub reference: Option<String>,
    /// Arrecadacao: the company, 4 digits or the 8 of a CNPJ root.
    pub company_id: Option<String>,
}

/// How a check digit is computed.
#[derive(Clone, Copy)]
enum Module {
    /// The DAC of a bancario barcode (`boleto.R4`).
    Bank,
    Ten,
    Eleven,
}

impl Module {
    /// The module of an arrecadacao, from the third digit of `s` (`boleto.R8`).
    fn of_slip(s: &str) -> Option<Self> {
        match s.get(2..3) {
            Some("6" | "7") => Some(Self::Ten),
            Some("8" | "9") => Some(Self::Eleven),
            _ => None,
        }
    }

    /// The check digit of `d`, whose digits are at the positions `at`.
    fn digit(
        self,
        t: &mut impl Trace,
        rule: &'static str,
        at: impl IntoIterator<Item = usize>,
        d: &[u32],
    ) -> u32 {
        match self {
            Self::Ten => mod10(t, rule, at, d),
            Self::Eleven => mod11_cyclic(t, rule, at, d),
            Self::Bank => {
                let sum = cyclic_sum(t, rule, at, d);
                let r = remainder(t, rule, sum, 11);
                if matches!(r, 0 | 1 | 10) {
                    t.note(rule, || "a remainder of 0, 1 or 10 gives 1".to_owned());
                    return 1;
                }
                t.note(rule, || format!("11 - {r} = {}", 11 - r));
                11 - r
            }
        }
    }
}

/// Whether each part of a line, cut at `ends`, ends in its check digit.
fn parts_ok(
    t: &mut impl Trace,
    rule: &'static str,
    line: &[u32],
    ends: &[usize],
    module: Module,
) -> bool {
    let mut start = 0;
    let mut ok = true;
    for &end in ends {
        let body = line.get(start..end - 1).unwrap_or(&[]);
        let expected = module.digit(t, rule, start + 1.., body);
        ok &= digit_is(t, rule, line, end, expected);
        start = end;
    }
    ok
}

/// The kind rule a canonical value breaks: a 47-digit line that starts with 8, or a 48-digit line
/// that does not (`boleto.R3`), or an arrecadacao identifier outside 6 to 9 (`boleto.R8`).
fn kind_rule(s: &str) -> Option<&'static str> {
    let slip = s.starts_with('8');
    if s.len() == if slip { BANK_LINE } else { SLIP_LINE } {
        return Some("boleto.R3");
    }
    (slip && Module::of_slip(s).is_none()).then_some("boleto.R8")
}

/// The canonical digits of a value of the right shape (`boleto.R1`-`R3`, `R8`).
fn shape(function: &'static str, value: &str) -> Result<String, Error> {
    let s = canonical(function, value, &SHAPE)?;
    kind_rule(&s).map_or(Ok(s), |rule| Err(invalid_input(function, rule)))
}

/// The parts of a value of this length that make the barcode, in the order of the barcode.
const fn layout(length: usize) -> &'static [Range<usize>] {
    match length {
        // R6: the DAC and the value come last in the line, and first in the barcode.
        BANK_LINE => &[0..4, 32..47, 4..9, 10..20, 21..31],
        SLIP_LINE => &[0..11, 12..23, 24..35, 36..47],
        _ => &[0..4, 4..BARCODE],
    }
}

/// The barcode of a value of [`shape`], and the rule of the first check digit that is wrong: the
/// one of the barcode (`boleto.R4`, `R9`), then those of the payment line (`boleto.R5`, `R10`).
fn read(s: String, t: &mut impl Trace) -> (String, Option<&'static str>) {
    let length = s.len();
    let slip = s.starts_with('8').then(|| Module::of_slip(&s)).flatten();
    let line_rule = match (length, slip) {
        (BANK_LINE, _) => {
            let ok = parts_ok(t, "boleto.R5", &digits(&s), &[10, 21, 32], Module::Ten);
            (!ok).then_some("boleto.R5")
        }
        (SLIP_LINE, Some(module)) => {
            let ok = parts_ok(t, "boleto.R10", &digits(&s), &[12, 24, 36, 48], module);
            (!ok).then_some("boleto.R10")
        }
        _ => None,
    };
    let parts = layout(length);
    let barcode = if length == BARCODE {
        s
    } else {
        let mut barcode = String::with_capacity(BARCODE);
        for part in parts {
            barcode.push_str(&s[part.clone()]);
        }
        barcode
    };
    let (rule, dv_at, module) = slip.map_or(("boleto.R4", 4, Module::Bank), |module| {
        ("boleto.R9", 3, module)
    });
    let mut d = digits(&barcode);
    let dv = d.remove(dv_at);
    let at = parts.iter().cloned().flatten().map(|i| i + 1);
    let body = at.clone().enumerate().filter(|(i, _)| *i != dv_at);
    let expected = module.digit(t, rule, body.map(|(_, at)| at), &d);
    let ok = t.digit(rule, at.skip(dv_at).take(1), [expected], expected == dv);
    (barcode, if ok { line_rule } else { Some(rule) })
}

/// The steps of `isValid`, for `brasili explain`.
pub(crate) fn explain(value: &str, t: &mut Recorder) -> Outcome {
    let s = shape("boleto.explain", value)?;
    let (_, wrong) = read(s.clone(), t);
    Ok((s, wrong.is_none()))
}

/// Options for [`generate_with`].
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct GenerateOptions {
    /// Return the digitable line (47 digits, masked) instead of the 44-digit barcode (`boleto.R25`).
    pub formatted: bool,
}

/// Digits of centavos as an amount with two decimals (`boleto.R16`, `R22`).
fn amount(cents: &str) -> String {
    let (whole, cents) = cents.split_at(cents.len() - 2);
    let whole = whole.trim_start_matches('0');
    let whole = if whole.is_empty() { "0" } else { whole };
    format!("{whole}.{cents}")
}

/// Whether `value` is a barcode or a payment line with valid check digits (`boleto.R1`-`R12`).
/// Never fails.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    shape("boleto.isValid", value).is_ok_and(|s| read(s, &mut ()).1.is_none())
}

/// The 44 digits of a barcode. A payment line is refused, and no check digit is checked
/// (`boleto.R15`).
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is not 44 digits.
pub fn parse(value: &str) -> Result<String, Error> {
    barcode("boleto.parse", value)
}

/// The 44 digits of a barcode. A payment line (47 or 48 digits) breaks `boleto.R15`.
fn barcode(function: &'static str, value: &str) -> Result<String, Error> {
    let s = canonical(function, value, &SHAPE)?;
    if s.len() == BARCODE {
        Ok(s)
    } else {
        Err(invalid_input(function, "boleto.R15"))
    }
}

/// The fields of a valid boleto. The due date is the one from 2025-02-22 on (`boleto.R19`).
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) for a bad shape or a due-date factor from 1 to 999;
/// [`ErrorKind::InvalidCheckDigit`](crate::ErrorKind::InvalidCheckDigit) for wrong check digits; [`ErrorKind::Unsupported`](crate::ErrorKind::Unsupported) for bank 988.
pub fn get_info(value: &str) -> Result<BoletoInfo, Error> {
    get_info_with(value, GetInfoOptions::default())
}

/// [`get_info`], with the due date nearest to `as_of`.
///
/// # Errors
///
/// As [`get_info`], and [`ErrorKind::InvalidArgument`](crate::ErrorKind::InvalidArgument) when `as_of` is not an ISO date or puts the due
/// date outside years 0001 to 9999.
pub fn get_info_with(value: &str, options: GetInfoOptions) -> Result<BoletoInfo, Error> {
    const FUNCTION: &str = "boleto.getInfo";
    let GetInfoOptions { as_of } = options;
    let first_day = match as_of {
        None => RESTART,
        Some(date) => {
            let day = parse_day(&date).ok_or_else(|| {
                invalid_argument(FUNCTION, "asOf", "C-OPT-2", "asOf is not an ISO date")
            })?;
            day - CYCLE / 2 + 1
        }
    };
    let (barcode, wrong) = read(shape(FUNCTION, value)?, &mut ());
    if let Some(rule) = wrong {
        return Err(bad_check_digit(FUNCTION, rule));
    }
    if barcode.starts_with('8') {
        return Ok(slip_info(&barcode));
    }
    let field = |from: usize, to: usize| barcode[from..to].to_owned();
    if field(0, 3) == "988" {
        return Err(unsupported(
            FUNCTION,
            "boleto.R17",
            "the fields of bank 988 are on hold",
        ));
    }
    Ok(BoletoInfo {
        r#type: "bancario".to_owned(),
        bank_code: Some(field(0, 3)),
        currency: Some(field(3, 4)),
        due_date: due_date(FUNCTION, &barcode[5..9], first_day)?,
        amount: Some(amount(&barcode[9..19])),
        free_field: field(19, 44),
        ..BoletoInfo::default()
    })
}

/// The date with a factor in the 9000 days from `first_day`; `None` for factor 0000
/// (`boleto.R13`, `R18`-`R20`).
fn due_date(function: &'static str, factor: &str, first_day: i64) -> Result<Option<String>, Error> {
    let factor: i64 = factor.parse().unwrap_or_default();
    match factor {
        0 => Ok(None),
        1..=999 => Err(invalid_input(function, "boleto.R20")),
        _ => {
            let day = first_day + (factor - (first_day - BASE)).rem_euclid(CYCLE);
            let date = iso_date(day);
            if date.is_none() {
                return Err(invalid_argument(
                    function,
                    "asOf",
                    "boleto.R19",
                    "asOf puts the due date outside years 0001 to 9999",
                ));
            }
            Ok(date)
        }
    }
}

/// The fields of an arrecadacao barcode (`boleto.R21`, `R22`).
fn slip_info(barcode: &str) -> BoletoInfo {
    let field = |from: usize, to: usize| barcode[from..to].to_owned();
    let (segment, value_type) = (field(1, 2), field(2, 3));
    let is_amount = matches!(value_type.as_str(), "6" | "8");
    let value = &barcode[4..15];
    let company_end = if segment == "6" { 23 } else { 19 };
    BoletoInfo {
        r#type: "arrecadacao".to_owned(),
        amount: is_amount.then(|| amount(value)),
        reference: (!is_amount).then(|| value.to_owned()),
        company_id: Some(field(15, company_end)),
        free_field: field(company_end, 44),
        segment: Some(segment),
        value_type: Some(value_type),
        ..BoletoInfo::default()
    }
}

/// The digitable line of a 44-digit barcode (`boleto.R24`, `R25`). Checks the shape only, not the
/// check digits.
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) for a value of the wrong shape, and
/// for an arrecadacao identifier outside 6 to 9 (`boleto.R8`).
pub fn format(value: &str) -> Result<String, Error> {
    let s = barcode("boleto.format", value)?;
    if s.starts_with('8') && Module::of_slip(&s).is_none() {
        return Err(invalid_input("boleto.format", "boleto.R8"));
    }
    Ok(ld_of(&s))
}

/// A random bancario barcode of 44 digits. Test data only (`boleto.R4`, `R26`).
#[must_use]
pub fn generate() -> String {
    generate_with(GenerateOptions::default())
}

/// [`generate`] with options. Test data only (`boleto.R4`, `R26`).
#[must_use]
pub fn generate_with(options: GenerateOptions) -> String {
    let first = BANK_FIRST
        .get(random::below(8) as usize)
        .copied()
        .unwrap_or('0');
    let factor = char::from_digit(1 + random::below(9), 10).unwrap_or('1');
    let body = format!(
        "{first}{}9{factor}{}",
        text(&random::digits(2)),
        text(&random::digits(38))
    );
    let s = format!(
        "{}{}{}",
        &body[..4],
        Module::Bank.digit(&mut (), "boleto.R4", 1.., &digits(&body)),
        &body[4..]
    );
    if options.formatted { ld_of(&s) } else { s }
}

/// The digitable line of a canonical 44-digit barcode: four blocks of an arrecadacao, each with its
/// check digit (`boleto.R24`), or the bancario layout (`boleto.R25`).
fn ld_of(s: &str) -> String {
    if let Some(module) = s.starts_with('8').then(|| Module::of_slip(s)).flatten() {
        return [0, 11, 22, 33]
            .iter()
            .map(|&at| {
                let block = &s[at..at + 11];
                let dv = module.digit(&mut (), "boleto.R10", at + 1.., &digits(block));
                format!("{block}-{dv}")
            })
            .collect::<Vec<_>>()
            .join(" ");
    }
    let with_dv = |field: &str| {
        format!(
            "{field}{}",
            mod10(&mut (), "boleto.R5", 1.., &digits(field))
        )
    };
    format!(
        "{} {} {} {} {}",
        mask(
            "ddddd.ddddd",
            &with_dv(&format!("{}{}", &s[..4], &s[19..24]))
        ),
        mask("ddddd.dddddd", &with_dv(&s[24..34])),
        mask("ddddd.dddddd", &with_dv(&s[34..44])),
        &s[4..5],
        &s[5..19]
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn as_of_moves_the_due_date_by_whole_cycles() {
        let line = "00190500954014481606906809350314337370000000100";
        let due = |as_of: &str| {
            let options = GetInfoOptions {
                as_of: Some(as_of.to_owned()),
            };
            get_info_with(line, options).unwrap().due_date.unwrap()
        };
        assert_eq!(due("2007-12-31"), "2007-12-31");
        assert_eq!(due("2030-01-01"), get_info(line).unwrap().due_date.unwrap());
    }

    #[test]
    fn generated_barcodes_and_lines_are_valid() {
        assert!(is_valid(&generate()));
        assert!(is_valid(&generate_with(GenerateOptions {
            formatted: true
        })));
    }

    #[test]
    fn generated_values_pass_get_info() {
        for _ in 0..200 {
            let barcode = generate();
            assert!(is_valid(&barcode));
            get_info(&barcode).unwrap();
            let line = generate_with(GenerateOptions { formatted: true });
            assert!(is_valid(&line));
            get_info(&line).unwrap();
        }
    }

    #[test]
    fn explain_reads_each_digit_at_its_own_position() {
        use crate::explain::{Recorder, Step};
        let line = "00190500954014481606906809350314337370000000100";
        let mut recorder = Recorder::default();
        assert!(explain(line, &mut recorder).unwrap().1);
        // The first payment line check digit sums the nine digits before it: positions 1 to 9.
        let first = recorder
            .checks
            .iter()
            .find(|c| c.rule == "boleto.R5")
            .unwrap();
        let Some(Step::Sum { terms, .. }) =
            first.steps.iter().find(|s| matches!(s, Step::Sum { .. }))
        else {
            panic!("no sum for boleto.R5");
        };
        let mut positions: Vec<usize> = terms.iter().filter_map(|t| t.position).collect();
        positions.sort_unstable();
        assert_eq!(positions, (1..=9).collect::<Vec<_>>());
        // The barcode check digit is the fifth digit of the barcode, at position 33 of the line,
        // and the sum takes the other 43 digits.
        let barcode = recorder
            .checks
            .iter()
            .find(|c| c.rule == "boleto.R4")
            .unwrap();
        assert_eq!(barcode.positions, vec![33]);
        let Some(Step::Sum { terms, .. }) =
            barcode.steps.iter().find(|s| matches!(s, Step::Sum { .. }))
        else {
            panic!("no sum for boleto.R4");
        };
        assert_eq!(terms.len(), 43);
    }
}
