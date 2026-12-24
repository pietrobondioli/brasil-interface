//! The steps of each check-digit computation, for `brasili explain` (DEC-360). Hidden from the
//! docs and not a stable API.
//!
//! The functions that check a digit take a [`Trace`] and report what they do to it. `is_valid`
//! passes `()`, which hears nothing; [`DOMAINS`] passes a [`Recorder`]. So the steps are those of
//! the check itself, not of a second copy.

use crate::Error;
use crate::{
    boleto, caepf, cei, certidao, cnh, cno, cnpj, cns, cpf, credit_card, gtin, iban, ie, isbn,
    legal_process, nfe_key, nfse_key, pis, pix_code, pix_key, renavam, rg, suframa, vin, voter_id,
};

/// One input of a weighted sum.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Term {
    /// Position in the canonical value, from 1. `None` for a digit computed on the way.
    pub position: Option<usize>,
    pub value: u32,
    pub weight: u32,
    pub product: u32,
    /// What the sum takes: the product, or the sum of its digits.
    pub added: u32,
}

/// One input of a computation that carries a running result from character to character.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Link {
    /// Position in the canonical value, from 1. `None` for the `00` in the place of the digits.
    pub position: Option<usize>,
    pub value: u32,
    /// The running remainder or CRC after this input.
    pub after: u32,
}

/// One step, with the id of the rule it applies.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Step {
    Sum {
        rule: &'static str,
        terms: Vec<Term>,
        total: u32,
    },
    Remainder {
        rule: &'static str,
        of: u32,
        modulus: u32,
        remainder: u32,
    },
    /// The inputs written side by side as one number, divided by 97.
    Mod97 {
        rule: &'static str,
        links: Vec<Link>,
    },
    /// CRC-16/CCITT-FALSE over the bytes.
    Crc {
        rule: &'static str,
        links: Vec<Link>,
    },
    Note {
        rule: &'static str,
        text: String,
    },
}

impl Step {
    /// Whether this is a sum that takes the character at `position`.
    fn reads(&self, position: usize) -> bool {
        matches!(self, Self::Sum { terms, .. } if terms.iter().any(|t| t.position == Some(position)))
    }
}

/// One check digit, or one group of characters checked together.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Check {
    pub rule: &'static str,
    /// Positions of the check digits in the canonical value, from 1. Empty when the rule has none.
    pub positions: Vec<usize>,
    pub steps: Vec<Step>,
    /// The texts the rule accepts there, the one a generator writes first.
    pub accepted: Vec<String>,
    pub ok: bool,
}

/// A rule of `isValid` that is not a check digit, such as "not all the same digit".
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Rule {
    pub rule: &'static str,
    pub text: &'static str,
    pub ok: bool,
}

/// Hears the steps of a check. Every method does nothing by default.
pub trait Trace {
    fn step(&mut self, _step: impl FnOnce() -> Step) {}

    /// Ends a check digit: the steps since the last one are its own.
    fn check(&mut self, _check: impl FnOnce() -> Check) {}

    /// Reports a rule and gives back whether it holds.
    fn rule(&mut self, _rule: &'static str, _text: &'static str, ok: bool) -> bool {
        ok
    }

    fn note(&mut self, rule: &'static str, text: impl FnOnce() -> String) {
        self.step(|| Step::Note { rule, text: text() });
    }

    /// Ends a check digit and gives back whether it holds.
    fn digit(
        &mut self,
        rule: &'static str,
        positions: impl IntoIterator<Item = usize>,
        accepted: impl IntoIterator<Item = impl ToString>,
        ok: bool,
    ) -> bool {
        self.check(|| Check {
            rule,
            positions: positions.into_iter().collect(),
            steps: Vec::new(),
            accepted: accepted.into_iter().map(|a| a.to_string()).collect(),
            ok,
        });
        ok
    }
}

impl Trace for () {}

/// Keeps everything it hears.
#[derive(Debug, Default)]
pub struct Recorder {
    steps: Vec<Step>,
    pub checks: Vec<Check>,
    pub rules: Vec<Rule>,
}

impl Trace for Recorder {
    fn step(&mut self, step: impl FnOnce() -> Step) {
        self.steps.push(step());
    }

    fn check(&mut self, check: impl FnOnce() -> Check) {
        let check = check();
        let mut steps = std::mem::take(&mut self.steps);
        // A sum reads an earlier check digit as written, so a wrong one changes this digit too.
        let mut notes: Vec<Step> = self
            .checks
            .iter()
            .filter(|earlier| !earlier.ok)
            .flat_map(|earlier| &earlier.positions)
            .filter(|at| steps.iter().any(|step| step.reads(**at)))
            .map(|at| Step::Note {
                rule: check.rule,
                text: format!("position {at} is read as written, and it is wrong"),
            })
            .collect();
        steps.append(&mut notes);
        self.checks.push(Check { steps, ..check });
    }

    fn rule(&mut self, rule: &'static str, text: &'static str, ok: bool) -> bool {
        self.rules.push(Rule { rule, text, ok });
        ok
    }
}

/// The canonical value and whether it is valid, or the library's error for a bad shape.
pub type Outcome = Result<(String, bool), Error>;

/// How a domain is explained.
#[derive(Debug, Clone, Copy)]
pub enum Explain {
    Value(fn(&str, &mut Recorder) -> Outcome),
    /// The rules depend on the state, given second.
    ValueAndUf(fn(&str, &str, &mut Recorder) -> Outcome),
}

/// Every domain with a check digit, by its spec name.
pub const DOMAINS: &[(&str, Explain)] = &[
    ("boleto", Explain::Value(boleto::explain)),
    ("caepf", Explain::Value(caepf::explain)),
    ("cei", Explain::Value(cei::explain)),
    ("certidao", Explain::Value(certidao::explain)),
    ("cnh", Explain::Value(cnh::explain)),
    ("cno", Explain::Value(cno::explain)),
    ("cnpj", Explain::Value(cnpj::explain)),
    ("cns", Explain::Value(cns::explain)),
    ("cpf", Explain::Value(cpf::explain)),
    ("creditCard", Explain::Value(credit_card::explain)),
    ("gtin", Explain::Value(gtin::explain)),
    ("iban", Explain::Value(iban::explain)),
    ("ie", Explain::ValueAndUf(ie::explain)),
    ("isbn", Explain::Value(isbn::explain)),
    ("legalProcess", Explain::Value(legal_process::explain)),
    ("nfeKey", Explain::Value(nfe_key::explain)),
    ("nfseKey", Explain::Value(nfse_key::explain)),
    ("pis", Explain::Value(pis::explain)),
    ("pixCode", Explain::Value(pix_code::explain)),
    ("pixKey", Explain::Value(pix_key::explain)),
    ("renavam", Explain::Value(renavam::explain)),
    ("rg", Explain::ValueAndUf(rg::explain)),
    ("suframa", Explain::Value(suframa::explain)),
    ("vin", Explain::Value(vin::explain)),
    ("voterId", Explain::Value(voter_id::explain)),
];

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{cnpj, cpf};

    fn notes(check: &Check) -> Vec<&str> {
        check
            .steps
            .iter()
            .filter_map(|step| match step {
                Step::Note { text, .. } => Some(text.as_str()),
                _ => None,
            })
            .collect()
    }

    #[test]
    fn a_later_sum_says_when_it_reads_a_wrong_check_digit() {
        let mut recorder = Recorder::default();
        cnpj::explain("11222333000191", &mut recorder).unwrap();
        assert_eq!(recorder.checks.len(), 2);
        let said = "position 13 is read as written, and it is wrong";
        assert!(!notes(&recorder.checks[0]).contains(&said));
        assert!(notes(&recorder.checks[1]).contains(&said));
    }

    #[test]
    fn a_later_sum_that_skips_the_wrong_digit_says_nothing() {
        let term = |position| Term {
            position: Some(position),
            value: 0,
            weight: 1,
            product: 0,
            added: 0,
        };
        let mut recorder = Recorder::default();
        let wrong = Check {
            rule: "t.R1",
            positions: vec![5],
            steps: vec![],
            accepted: vec![],
            ok: false,
        };
        recorder.check(|| wrong);
        recorder.step(|| Step::Sum {
            rule: "t.R2",
            terms: vec![term(7)],
            total: 0,
        });
        recorder.check(|| Check {
            rule: "t.R2",
            positions: vec![],
            steps: vec![],
            accepted: vec![],
            ok: true,
        });
        assert_eq!(notes(&recorder.checks[1]), Vec::<&str>::new());
    }

    #[test]
    fn a_rule_that_holds_or_fails_is_reported_as_it_is() {
        let mut valid = Recorder::default();
        assert!(cpf::explain("52998224725", &mut valid).unwrap().1);
        let mut all_same = Recorder::default();
        assert!(!cpf::explain("00000000000", &mut all_same).unwrap().1);
        assert!(
            all_same
                .rules
                .iter()
                .any(|rule| rule.rule == "cpf.R5" && !rule.ok)
        );
    }
}
