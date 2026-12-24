//! `brasili explain <domain> <value> [uf]`, and the same as the op `explain` of the MCP tool
//! `inspect` (DEC-360). The steps come from the library's own checks; this file only writes them.

use std::fmt::Write;
use std::process::ExitCode;

use brasil_interface::explain::{Check, DOMAINS, Explain, Link, Recorder, Rule, Step, Term};
use clap::builder::PossibleValuesParser;
use clap::error::ErrorKind;
use clap::{Arg, ArgMatches, Command};
use serde_json::{Map, Value, json};

use crate::call::Failure;
use crate::generated::{self, McpMember};
use crate::output;

pub const OP: &str = "explain";
/// Inputs per line in the plain text, so a boleto fits a terminal of 80 columns.
const PER_LINE: usize = 14;

/// What the check digits of a domain cannot catch, by its spec rule.
const LIMITS: &[(&str, &str, &str)] = &[
    (
        "cnpj",
        "cnpj.R13",
        "in positions 1-12, 6 and A, or values a multiple of 11 apart, can swap unnoticed",
    ),
    (
        "cpf",
        "cpf.R11",
        "a wrong digit at position 1 or 6 can leave both check digits valid",
    ),
];

/// The domains explained in a mode that is not the default of `isValid`, with the rule that says so.
const MODES: &[(&str, &str, &str, &str)] = &[(
    "vin",
    "strict",
    "vin.R9",
    "isValid is permissive by default and does not check the digit",
)];

/// The members `explain` adds to the MCP tool `inspect`: the domains that take a value, and the
/// two whose rules depend on the state.
pub const MCP_MEMBERS: &[McpMember] = &[
    McpMember {
        tool: "inspect",
        line: "- <domain>.explain(value): The check-digit calculation of a value, step by step, with the id of each rule. Domains: boleto, caepf, cei, certidao, cnh, cno, cnpj, cns, cpf, creditCard, gtin, iban, isbn, legalProcess, nfeKey, nfseKey, pis, pixCode, pixKey, renavam, suframa, vin, voterId. A wrong check digit gives the steps with valid false, not an error.",
        input: r#"{"type":"object","properties":{"domain":{"type":"string","enum":["boleto","caepf","cei","certidao","cnh","cno","cnpj","cns","cpf","creditCard","gtin","iban","isbn","legalProcess","nfeKey","nfseKey","pis","pixCode","pixKey","renavam","suframa","vin","voterId"]},"op":{"type":"string","const":"explain"},"args":{"type":"array","prefixItems":[{"type":"string"}],"items":false,"minItems":1,"maxItems":1},"options":{"type":"object","properties":{},"additionalProperties":false}},"required":["domain","op","args"],"additionalProperties":false}"#,
        output: OUTPUT,
        object: true,
    },
    McpMember {
        tool: "inspect",
        line: "- <domain>.explain(value, uf): The same for ie and rg, whose rules depend on the state.",
        input: r#"{"type":"object","properties":{"domain":{"type":"string","enum":["ie","rg"]},"op":{"type":"string","const":"explain"},"args":{"type":"array","prefixItems":[{"type":"string"},{"type":"string"}],"items":false,"minItems":2,"maxItems":2},"options":{"type":"object","properties":{},"additionalProperties":false}},"required":["domain","op","args"],"additionalProperties":false}"#,
        output: OUTPUT,
        object: true,
    },
];

const OUTPUT: &str = r#"{"type":"object","properties":{"domain":{"type":"string"},"value":{"type":"string"},"valid":{"type":"boolean"},"mode":{"type":["object","null"],"properties":{"name":{"type":"string"},"rule":{"type":"string"},"text":{"type":"string"}},"required":["name","rule","text"],"additionalProperties":false},"checkDigits":{"type":"array","items":{"type":"object","properties":{"rule":{"type":"string"},"positions":{"type":"array","items":{"type":"integer"}},"steps":{"type":"array","items":{"type":"object","properties":{"kind":{"type":"string","enum":["sum","remainder","mod97","crc16","note"]},"rule":{"type":"string"}},"required":["kind","rule"]}},"expected":{"type":["string","null"]},"accepted":{"type":"array","items":{"type":"string"}},"found":{"type":["string","null"]},"ok":{"type":"boolean"}},"required":["rule","positions","steps","expected","accepted","found","ok"],"additionalProperties":false}},"rules":{"type":"array","items":{"type":"object","properties":{"rule":{"type":"string"},"text":{"type":"string"},"ok":{"type":"boolean"}},"required":["rule","text","ok"],"additionalProperties":false}},"limits":{"type":"array","items":{"type":"object","properties":{"rule":{"type":"string"},"text":{"type":"string"}},"required":["rule","text"],"additionalProperties":false}}},"required":["domain","value","valid","mode","checkDigits","rules","limits"],"additionalProperties":false}"#;

/// The clap command. An unknown domain exits 2 with the list of domains.
#[must_use]
pub fn command() -> Command {
    let domains: Vec<&str> = DOMAINS.iter().map(|(name, _)| cli_name(name)).collect();
    let with_uf = DOMAINS
        .iter()
        .filter(|(_, explain)| matches!(explain, Explain::ValueAndUf(_)))
        .map(|(name, _)| ("domain", cli_name(name)));
    Command::new(OP)
        .about("Show how the check digits of a value are calculated, step by step")
        .long_about(
            "Show how the check digits of a value are calculated, step by step, with the id of the \
             spec rule of each step.\n\nExit code: 0 for a valid value; 1 for a wrong check digit, \
             with every step, or for a value of the wrong form; 2 for a domain with no check digit.",
        )
        .arg(
            Arg::new("domain")
                .required(true)
                .value_parser(PossibleValuesParser::new(domains)),
        )
        .arg(
            Arg::new("value")
                .required(true)
                .allow_hyphen_values(true)
                .help("The value, with or without its mask"),
        )
        .arg(
            Arg::new("uf")
                .required_if_eq_any(with_uf)
                .help("The state, for ie and rg only"),
        )
}

/// The command line name of a domain, as in the generated commands.
fn cli_name(domain: &str) -> &'static str {
    generated::COMMANDS
        .iter()
        .copied()
        .flatten()
        .find(|c| c.domain == domain)
        .map_or("", |c| c.cli_domain)
}

/// Runs the command and prints the steps.
#[must_use]
pub fn run(matches: &ArgMatches, json: bool) -> ExitCode {
    let word = |name: &str| matches.get_one::<String>(name).map(String::as_str);
    let domain = word("domain").unwrap_or_default();
    let args: Vec<&str> = [word("value"), word("uf")].into_iter().flatten().collect();
    let entry = DOMAINS.iter().find(|(name, _)| cli_name(name) == domain);
    let outcome = entry.and_then(|entry| Report::new(entry, &args));
    match outcome {
        None => command()
            .bin_name("brasili explain")
            .error(
                ErrorKind::TooManyValues,
                format!("{domain} takes no state: only ie and rg do"),
            )
            .exit(),
        Some(Ok(report)) => {
            let text = if json {
                format!("{}\n", json!({ "returns": report.to_json() }))
            } else {
                report.to_text()
            };
            output::write(&text).unwrap_or_else(|| ExitCode::from(u8::from(!report.valid)))
        }
        Some(Err(failure)) => {
            if json {
                let text = failure.to_json().to_string();
                return output::line(&text).unwrap_or(ExitCode::FAILURE);
            }
            let (kind, function, message) = failure.parts();
            eprintln!(
                "{}",
                output::escape(&format!("{function}: {kind}: {message}"))
            );
            ExitCode::FAILURE
        }
    }
}

/// The op `explain` of an MCP call: `domain` by its spec name.
///
/// # Errors
///
/// The library's error for a value of the wrong form, or [`Failure::Request`] for a domain with no
/// check digit or for the wrong arguments.
pub fn call(domain: &str, args: &[Value], options: &Map<String, Value>) -> Result<Value, Failure> {
    let id = format!("{domain}.{OP}");
    let Some(entry) = DOMAINS.iter().find(|(name, _)| *name == domain) else {
        // A domain of the spec without a check digit, or a name that is no domain at all.
        let spec_domain = generated::COMMANDS
            .iter()
            .copied()
            .flatten()
            .any(|c| c.domain == domain);
        let message = if spec_domain {
            "this domain has no check digit".to_owned()
        } else {
            format!("no function {id} for this tool")
        };
        return Err(Failure::request(id, message));
    };
    if !options.is_empty() {
        return Err(Failure::request(id, "explain takes no options"));
    }
    let words: Option<Vec<&str>> = args.iter().map(Value::as_str).collect();
    let report = words.and_then(|words| Report::new(entry, &words));
    let message = "args must be [value], or [value, uf] for ie and rg";
    report
        .ok_or_else(|| Failure::request(id, message))?
        .map(|report| report.to_json())
}

struct Report {
    domain: &'static str,
    /// The canonical value, which the positions count in.
    value: String,
    valid: bool,
    checks: Vec<Check>,
    rules: Vec<Rule>,
}

impl Report {
    /// `None` when the domain does not take this number of arguments.
    fn new(
        &(domain, explain): &(&'static str, Explain),
        args: &[&str],
    ) -> Option<Result<Self, Failure>> {
        let mut heard = Recorder::default();
        let outcome = match (explain, args) {
            (Explain::Value(f), [value]) => f(value, &mut heard),
            (Explain::ValueAndUf(f), [value, uf]) => f(value, uf, &mut heard),
            _ => return None,
        };
        let report = outcome.map(|(value, valid)| Self {
            domain,
            value,
            valid,
            checks: heard.checks,
            rules: heard.rules,
        });
        Some(report.map_err(Failure::from))
    }

    /// The characters at these positions.
    fn at(&self, positions: &[usize]) -> String {
        let chars = positions.iter().map(|at| self.value.chars().nth(at - 1));
        chars.flatten().collect()
    }

    /// The character of one input: the one written there, or the digit computed on the way.
    fn char(&self, position: Option<usize>, value: u32) -> String {
        position.map_or_else(|| value.to_string(), |at| self.at(&[at]))
    }

    fn to_json(&self) -> Value {
        let checks: Vec<Value> = self
            .checks
            .iter()
            .map(|check| {
                json!({
                    "rule": check.rule,
                    "positions": check.positions,
                    "steps": check.steps.iter().map(|step| self.step_json(step)).collect::<Vec<_>>(),
                    "expected": check.accepted.first(),
                    "accepted": check.accepted,
                    "found": (!check.positions.is_empty()).then(|| self.at(&check.positions)),
                    "ok": check.ok,
                })
            })
            .collect();
        let rules: Vec<Value> = self
            .rules
            .iter()
            .map(|r| json!({ "rule": r.rule, "text": r.text, "ok": r.ok }))
            .collect();
        json!({
            "domain": self.domain,
            "value": self.value,
            "valid": self.valid,
            "mode": self.mode().map(|(name, rule, text)| json!({ "name": name, "rule": rule, "text": text })),
            "checkDigits": checks,
            "rules": rules,
            "limits": self.limits().map(|(rule, text)| json!({ "rule": rule, "text": text })).collect::<Vec<_>>(),
        })
    }

    /// Name, rule and text of the mode, for a domain of [`MODES`].
    fn mode(&self) -> Option<(&'static str, &'static str, &'static str)> {
        let mut modes = MODES.iter().filter(|(domain, ..)| *domain == self.domain);
        modes
            .next()
            .map(|(_, name, rule, text)| (*name, *rule, *text))
    }

    fn limits(&self) -> impl Iterator<Item = (&'static str, &'static str)> {
        let of_domain = LIMITS.iter().filter(|(domain, ..)| *domain == self.domain);
        of_domain.map(|(_, rule, text)| (*rule, *text))
    }

    fn step_json(&self, step: &Step) -> Value {
        match step {
            Step::Sum { rule, terms, total } => json!({
                "kind": "sum",
                "rule": rule,
                "inputs": terms.iter().map(|t| json!({
                    "position": t.position,
                    "char": self.char(t.position, t.value),
                    "value": t.value,
                    "weight": t.weight,
                    "product": t.product,
                    "added": t.added,
                })).collect::<Vec<_>>(),
                "sum": total,
            }),
            Step::Remainder {
                rule,
                of,
                modulus,
                remainder,
            } => json!({
                "kind": "remainder",
                "rule": rule,
                "of": of,
                "modulus": modulus,
                "remainder": remainder,
            }),
            Step::Mod97 { rule, links } => json!({
                "kind": "mod97",
                "rule": rule,
                "inputs": links.iter().map(|l| json!({
                    "position": l.position,
                    "char": self.char(l.position, l.value),
                    "value": l.value,
                    "remainder": l.after,
                })).collect::<Vec<_>>(),
                "number": number(links),
                "modulus": 97,
                "remainder": last(links),
            }),
            Step::Crc { rule, links } => json!({
                "kind": "crc16",
                "rule": rule,
                "inputs": links.iter().map(|l| json!({
                    "position": l.position,
                    "char": self.char(l.position, l.value),
                    "value": l.value,
                    "crc": format!("{:04X}", l.after),
                })).collect::<Vec<_>>(),
                "polynomial": "1021",
                "initial": "FFFF",
                "crc": format!("{:04X}", last(links)),
            }),
            Step::Note { rule, text } => json!({ "kind": "note", "rule": rule, "text": text }),
        }
    }

    fn to_text(&self) -> String {
        let mut out = format!("{} {}\n", self.domain, output::escape(&self.value));
        if let Some((name, rule, text)) = self.mode() {
            line(&mut out, rule, &format!("{name} mode: {text}"));
        }
        for check in &self.checks {
            self.write_check(&mut out, check);
        }
        // Only a valid value can be said to have no check digit. A value that fails without one, such
        // as a CNS whose first digit is wrong (cns.R3), says what failed in its rule line.
        if self.checks.is_empty() && self.valid {
            out.push_str("\nThis value has no check digit.\n");
        }
        if !self.rules.is_empty() {
            out.push_str("\nOther rules\n");
        }
        for rule in &self.rules {
            let mark = if rule.ok { "ok" } else { "FAILS" };
            line(&mut out, rule.rule, &format!("{}: {mark}", rule.text));
        }
        for (rule, text) in self.limits() {
            out.push_str("\nKnown limit\n");
            line(&mut out, rule, text);
        }
        let verdict = if self.valid { "valid" } else { "not valid" };
        out.push('\n');
        out.push_str(verdict);
        if let Some((name, ..)) = self.mode() {
            let _ = write!(out, " in {name} mode");
        }
        out.push('\n');
        out
    }

    fn write_check(&self, out: &mut String, check: &Check) {
        let title = match check.positions.as_slice() {
            [] => "Whole number".to_owned(),
            [at] => format!("Check digit at position {at}"),
            [first, .., last] => format!("Check digits at positions {first} to {last}"),
        };
        out.push('\n');
        out.push_str(&title);
        out.push('\n');
        for step in &check.steps {
            self.write_step(out, step);
        }
        let mark = if check.ok { "ok" } else { "WRONG" };
        let verdict = if check.positions.is_empty() {
            mark.to_owned()
        } else {
            let accepted = check.accepted.join(" or ");
            format!(
                "expected {accepted}, found {}: {mark}",
                self.at(&check.positions)
            )
        };
        line(out, check.rule, &verdict);
    }

    fn write_step(&self, out: &mut String, step: &Step) {
        match step {
            Step::Sum { rule, terms, total } => {
                let text = if terms.iter().any(|t| t.added != t.product) {
                    "each value times its weight, a product above 9 as the sum of its digits"
                } else {
                    "each value times its weight"
                };
                line(out, rule, text);
                self.write_terms(out, terms);
                line(out, rule, &format!("sum = {total}"));
            }
            Step::Remainder {
                rule,
                of,
                modulus,
                remainder,
            } => line(out, rule, &format!("{of} mod {modulus} = {remainder}")),
            Step::Mod97 { rule, links } => {
                line(
                    out,
                    rule,
                    "the digits as one number, with 00 for the check digits",
                );
                self.write_links(out, links, "remainder", |after| after.to_string());
                let text = format!("{} mod 97 = {}", number(links), last(links));
                line(out, rule, &text);
            }
            Step::Crc { rule, links } => {
                line(
                    out,
                    rule,
                    "CRC-16, polynomial 1021, from FFFF, byte by byte",
                );
                self.write_links(out, links, "crc", |after| format!("{after:04X}"));
                line(out, rule, &format!("crc = {:04X}", last(links)));
            }
            Step::Note { rule, text } => line(out, rule, text),
        }
    }

    fn write_terms(&self, out: &mut String, terms: &[Term]) {
        for terms in terms.chunks(PER_LINE) {
            row(out, "position", terms, |t| position(t.position));
            row(out, "character", terms, |t| self.char(t.position, t.value));
            row(out, "value", terms, |t| t.value.to_string());
            row(out, "weight", terms, |t| t.weight.to_string());
            row(out, "product", terms, |t| t.product.to_string());
            if terms.iter().any(|t| t.added != t.product) {
                row(out, "its digits", terms, |t| t.added.to_string());
            }
            out.push('\n');
        }
    }

    fn write_links(
        &self,
        out: &mut String,
        links: &[Link],
        running: &str,
        after: impl Fn(u32) -> String,
    ) {
        for links in links.chunks(PER_LINE) {
            row(out, "position", links, |l| position(l.position));
            row(out, "character", links, |l| {
                // A space would leave a hole in the row.
                self.char(l.position, l.value).replace(' ', "sp")
            });
            row(out, "value", links, |l| l.value.to_string());
            row(out, running, links, |l| after(l.after));
            out.push('\n');
        }
    }
}

/// The values side by side: the number that is divided by 97.
fn number(links: &[Link]) -> String {
    links.iter().map(|l| l.value.to_string()).collect()
}

fn last(links: &[Link]) -> u32 {
    links.last().map_or(0, |l| l.after)
}

fn position(position: Option<usize>) -> String {
    position.map_or_else(|| "-".to_owned(), |at| at.to_string())
}

/// A line of text after its rule id.
fn line(out: &mut String, rule: &str, text: &str) {
    // Writing to a String cannot fail.
    let _ = writeln!(out, "  {rule:<16} {}", output::escape(text));
}

/// A table row: its name, then one cell per input.
fn row<T>(out: &mut String, name: &str, items: &[T], cell: impl Fn(&T) -> String) {
    let _ = write!(out, "    {name:<10}");
    for item in items {
        let _ = write!(out, "{:>4} ", output::escape(&cell(item)));
    }
    out.truncate(out.trim_end().len());
    out.push('\n');
}
