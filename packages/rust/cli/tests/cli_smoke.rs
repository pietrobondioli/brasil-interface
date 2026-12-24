//! Runs the shared spec cases through the real binary, and checks batch mode and the network
//! commands, which talk to the replay server.

#[path = "../../conformance/tests/replay/mod.rs"]
mod replay;

use std::error::Error;
use std::io::Write;
use std::process::{Command, Output, Stdio};

use brasili::generated::{COMMANDS, Kind};
use serde_json::{Value, json};

use replay::{Replay, cases, domain, get};

type TestResult = Result<(), Box<dyn Error>>;

fn bin() -> Command {
    Command::new(env!("CARGO_BIN_EXE_brasili"))
}

/// `voterId` -> `voter-id`, `isValid` -> `is-valid`.
#[test]
fn a_usage_error_escapes_what_was_typed() -> TestResult {
    // Clap strips the complete escape sequences itself, so the probe is a bidirectional control.
    let out = bin().arg("a\u{202e}b").output()?;
    assert_eq!(out.status.code(), Some(2));
    let stderr = String::from_utf8(out.stderr)?;
    assert!(!stderr.contains('\u{202e}'), "{stderr}");
    assert!(stderr.contains("'a\\u{202e}b'"), "{stderr}");
    // The line breaks of clap's own message stay.
    assert!(stderr.contains("\n\nUsage: "), "{stderr}");
    Ok(())
}

#[test]
fn a_line_break_in_what_was_typed_does_not_start_a_line() -> TestResult {
    let out = bin().arg("a\nerror: fake\rb").output()?;
    assert_eq!(out.status.code(), Some(2));
    let stderr = String::from_utf8(out.stderr)?;
    assert!(
        !stderr.lines().any(|line| line.starts_with("error: fake")),
        "{stderr}"
    );
    assert!(stderr.contains("'a\\u{a}error: fake\\u{d}b'"), "{stderr}");
    let out = bin()
        .args(["data", "export", "cbo", "--format", "a\nb\rc"])
        .output()?;
    assert_eq!(out.status.code(), Some(2));
    let stderr = String::from_utf8(out.stderr)?;
    assert!(
        !stderr.lines().any(|line| line.starts_with('b')),
        "{stderr}"
    );
    assert!(stderr.contains("'a\\u{a}b\\u{d}c'"), "{stderr}");
    Ok(())
}

#[test]
fn a_flag_with_a_line_break_in_the_tip_does_not_start_a_line() -> TestResult {
    // The unknown flag comes after the arguments, so clap's tip quotes it too.
    let out = bin()
        .args([
            "cpf",
            "is-valid",
            "172.868.097-25",
            "--x\nerror: fake\u{202e}\u{1b}",
        ])
        .output()?;
    assert_eq!(out.status.code(), Some(2));
    let stderr = String::from_utf8(out.stderr)?;
    assert!(stderr.contains("tip: "), "{stderr}");
    assert!(
        !stderr.lines().any(|line| line.starts_with("error: fake")),
        "{stderr}"
    );
    assert!(
        !stderr.contains('\u{202e}') && !stderr.contains('\u{1b}'),
        "{stderr}"
    );
    assert!(
        stderr.contains("--x\\u{a}error: fake\\u{202e}\\u{1b}"),
        "{stderr}"
    );
    Ok(())
}

#[test]
fn notice_prints_the_notice_of_every_table_that_has_one() -> TestResult {
    let out = bin().arg("notice").output()?;
    assert!(out.status.success());
    let stdout = String::from_utf8(out.stdout)?;
    assert!(
        stdout.contains("Creative Commons Atribuição-SemDerivações 3.0"),
        "{stdout}"
    );
    assert!(stdout.contains("Aviso: tabela de bancos"), "{stdout}");
    Ok(())
}

fn kebab(ident: &str) -> String {
    let mut out = String::new();
    for (i, c) in ident.chars().enumerate() {
        if c.is_ascii_uppercase() {
            if i > 0 {
                out.push('-');
            }
            out.push(c.to_ascii_lowercase());
        } else {
            out.push(c);
        }
    }
    out
}

fn run(args: &[&str]) -> std::io::Result<Output> {
    bin().args(args).output()
}

/// A JSON argument as the word the command line takes: text as it is, anything else as JSON.
fn word(value: &Value) -> String {
    value
        .as_str()
        .map_or_else(|| value.to_string(), str::to_owned)
}

/// The command of a case, and what it must print with which exit code. `None` for a case with a
/// property or a pattern.
fn command(case: &Value) -> Option<(Vec<String>, i32, Value)> {
    let (domain, op) = get(case, "fn").as_str()?.split_once('.')?;
    let mut argv = vec![kebab(domain), kebab(op), "--json".to_owned()];
    for (name, value) in get(case, "options").as_object().into_iter().flatten() {
        // A bool flag takes no value (C-NAME-6), so `--formatted yes` cannot be typed. The eval
        // conformance run covers that case with the JSON options.
        if name == "formatted" && !value.is_boolean() {
            return None;
        }
        // A null option is absent (DEC-334), but the command line has no null: `--mode null` is a
        // word. The eval conformance run covers the JSON null.
        if value.is_null() {
            return None;
        }
        match value {
            Value::Bool(true) => argv.push(format!("--{}", kebab(name))),
            Value::Bool(false) => argv.push(format!("--no-{}", kebab(name))),
            _ => {
                argv.push(format!("--{}", kebab(name)));
                argv.push(word(value));
            }
        }
    }
    let words = get(case, "args");
    // Text in place of a number is the number on the command line. The eval conformance run covers it.
    let id = get(case, "fn");
    let command = COMMANDS.iter().copied().flatten().find(|c| c.id == id)?;
    let mut kinds = command.params.iter().map(|(_, kind)| kind);
    if (words.as_array()?.iter()).any(|a| kinds.next() == Some(&Kind::Int) && a.is_string()) {
        return None;
    }
    argv.extend(words.as_array()?.iter().map(word));
    let expect = &get(case, "expect");
    if let Some(error) = expect.get("error") {
        return Some((argv, 1, get(error, "kind").clone()));
    }
    let returns = expect.get("returns")?;
    Some((argv, 0, json!({ "returns": returns })))
}

#[test]
fn spec_cases_match_the_binary() -> TestResult {
    let mut ran = 0;
    let mut failures = Vec::new();
    for case in cases("spec/cases")? {
        if get(&case, "package").as_str() == Some("apis") {
            continue;
        }
        let Some((argv, code, want)) = command(&case) else {
            continue;
        };
        ran += 1;
        let output = bin().args(&argv).output()?;
        let mut got: Value = serde_json::from_slice(&output.stdout).unwrap_or_default();
        if code == 1 {
            got = got["error"]["kind"].clone();
        }
        if output.status.code() != Some(code) || got != want {
            failures.push(format!("{}: {argv:?} {output:?}", case["id"]));
        }
    }
    assert!(ran > 600, "only {ran} cases ran");
    let count = failures.len();
    assert!(count == 0, "{count} failures:\n{}", failures.join("\n"));
    Ok(())
}

fn batch(args: &[&str], input: &str) -> std::io::Result<Output> {
    let mut child = bin()
        .args(args)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()?;
    if let Some(mut stdin) = child.stdin.take() {
        stdin.write_all(input.as_bytes())?;
    }
    child.wait_with_output()
}

#[test]
fn batch_prints_one_line_per_value() -> TestResult {
    let output = batch(
        &["cpf", "is-valid", "-"],
        "172.868.097-25\n886.771.867-35\n000\n",
    )?;
    assert_eq!(output.status.code(), Some(0));
    assert_eq!(
        String::from_utf8_lossy(&output.stdout),
        "true\ntrue\nfalse\n"
    );
    Ok(())
}

#[test]
fn batch_reports_each_error_on_its_line_and_exits_1() -> TestResult {
    let output = batch(&["cpf", "parse", "-"], "172.868.097-25\n12\n")?;
    assert_eq!(output.status.code(), Some(1));
    assert_eq!(
        String::from_utf8_lossy(&output.stdout),
        "17286809725\ncpf.parse: invalid_input: wrong length or characters\n"
    );
    Ok(())
}

#[test]
fn batch_reads_the_first_argument_and_keeps_the_others() -> TestResult {
    let output = batch(
        &["municipality", "get-code-by-name", "-", "SP"],
        "São Paulo\nNowhere\n",
    )?;
    assert_eq!(String::from_utf8_lossy(&output.stdout), "3550308\nnull\n");
    Ok(())
}

#[test]
fn municipality_list_prints_every_municipality() -> TestResult {
    // municipality.list has no shared case (DEC-256), so this is the only CLI check of it.
    let output = run(&["municipality", "list"])?;
    assert_eq!(output.status.code(), Some(0));
    let rows: Value = serde_json::from_slice(&output.stdout)?;
    assert_eq!(rows.as_array().map(Vec::len), Some(5571));
    Ok(())
}

#[test]
fn usage_errors_exit_2() -> TestResult {
    assert_eq!(run(&["cpf", "is-valid"])?.status.code(), Some(2));
    assert_eq!(run(&["cpf", "generate", "x"])?.status.code(), Some(2));
    assert_eq!(
        run(&["voter-id", "is-valid", "1", "--mode", "loose"])?
            .status
            .code(),
        Some(2)
    );
    Ok(())
}

#[test]
fn generate_help_says_test_data_only() -> TestResult {
    let output = run(&["cpf", "generate", "--help"])?;
    let text = String::from_utf8_lossy(&output.stdout).to_lowercase();
    assert!(text.contains("test data only"), "{text}");
    assert!(text.contains("provenance: consensus"), "{text}");
    Ok(())
}

/// The stdin wording is set in cli/src/main.rs, not in the spec. This pins the CLI's own help.
#[test]
fn a_record_says_one_json_object_and_only_the_first_argument_reads_stdin() -> TestResult {
    let text = String::from_utf8_lossy(&run(&["pix-code", "build", "--help"])?.stdout).into_owned();
    assert!(
        text.contains("One JSON object, or - to read one per line from stdin"),
        "{text}"
    );
    let text =
        String::from_utf8_lossy(&run(&["bcb-ptax", "get-rate", "--help"])?.stdout).into_owned();
    // clap puts each argument's help on the line under its name.
    let help = |name: &str| {
        let lines: Vec<&str> = text.lines().collect();
        let at = lines.iter().position(|l| l.trim() == name).unwrap_or(0);
        lines.get(at + 1).copied().unwrap_or("").trim().to_owned()
    };
    assert!(
        help("<currency>").contains("to read one per line"),
        "{text}"
    );
    assert!(!help("<date>").contains("to read one per line"), "{text}");
    Ok(())
}

#[test]
fn a_failed_call_prints_its_error_on_stderr() -> TestResult {
    let output = run(&["cpf", "parse", "12"])?;
    assert_eq!(output.status.code(), Some(1));
    assert_eq!(output.stdout, Vec::<u8>::new());
    assert_eq!(
        String::from_utf8_lossy(&output.stderr),
        "cpf.parse: invalid_input: wrong length or characters\n"
    );
    Ok(())
}

#[test]
fn a_json_error_names_its_rule_in_a_command_and_in_explain() -> TestResult {
    let output = run(&["cpf", "parse", "12", "--json"])?;
    let got: Value = serde_json::from_slice(&output.stdout)?;
    assert_eq!(got["error"]["rule"], "cpf.R1");
    let output = run(&["explain", "cpf", "1234", "--json"])?;
    let got: Value = serde_json::from_slice(&output.stdout)?;
    assert_eq!(got["error"]["rule"], "cpf.R1");
    Ok(())
}

#[test]
fn batch_stops_on_unreadable_input() -> TestResult {
    let output = batch(&["cpf", "is-valid", "-"], "")?;
    assert_eq!(output.status.code(), Some(0));
    let output = {
        let mut child = bin()
            .args(["cpf", "is-valid", "-"])
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::piped())
            .spawn()?;
        if let Some(mut stdin) = child.stdin.take() {
            stdin.write_all(&[0xff, b'\n'])?;
        }
        child.wait_with_output()?
    };
    assert_eq!(output.status.code(), Some(1));
    assert!(String::from_utf8_lossy(&output.stderr).contains("cannot read stdin"));
    Ok(())
}

/// The spec case with this fixture.
fn case(name: &str) -> Result<Value, Box<dyn Error>> {
    let found = cases("spec/cases")?
        .into_iter()
        .find(|c| get(c, "fixture") == name);
    Ok(found.ok_or("no case has the fixture")?)
}

#[test]
fn each_network_domain_runs_as_a_command() -> TestResult {
    let replay = Replay::start()?;
    for (fixture, command) in [
        ("estados", "ibge list-states"),
        ("sgs-433-2024-q1", "bcb-sgs get-series"),
        ("isbn-9788535902778", "brasil-api isbn"),
        ("viacep-01001000", "cep get-address-info"),
        ("bancos-trecho-synthetic", "brasil-api banks"),
        ("cnpj-banco-do-brasil", "brasil-api cnpj"),
        ("cptec-previsao-244", "brasil-api cptec"),
        ("ddd-11", "brasil-api ddd"),
        ("fipe-marcas", "brasil-api fipe"),
        ("feriados-2026", "brasil-api holidays"),
        ("ncm-84713012", "brasil-api ncm"),
        (
            "participantes-trecho-synthetic",
            "brasil-api pix-participants",
        ),
        (
            "registrobr-disponivel",
            "brasil-api registro-br-availability",
        ),
        ("taxas", "brasil-api rates"),
        ("focus-ipca-recorte", "bcb-focus get-expectations"),
        ("ptax-usd-2024-03-15", "bcb-ptax get-rate"),
        ("municipio-boa-vista", "ibge get-municipality"),
        ("cnae-4929902", "ibge get-cnae"),
    ] {
        let case = case(fixture)?;
        let base_url = replay.base_url(&case);
        let words: Vec<String> = case["args"]
            .as_array()
            .ok_or("args")?
            .iter()
            .map(|a| a.as_str().map_or_else(|| a.to_string(), str::to_owned))
            .collect();
        let mut args: Vec<&str> = command.split(' ').collect();
        args.extend(words.iter().map(String::as_str));
        args.extend(["--json", "--timeout", "5", "--base-url", &base_url]);
        let output = run(&args)?;
        let got: Value = serde_json::from_slice(&output.stdout)?;
        assert_eq!(got["returns"], case["expect"]["returns"], "{args:?}");
        assert_eq!(output.status.code(), Some(0));
        assert_eq!(replay.unmet(&case)?, "", "{}", domain(&case));
    }
    Ok(())
}

#[test]
fn text_that_is_not_a_number_is_refused() -> TestResult {
    let output = run(&["bcb-sgs", "get-series", "selic", "2024-01-01", "2024-01-31"])?;
    assert_eq!(output.status.code(), Some(1));
    assert_eq!(
        String::from_utf8_lossy(&output.stderr),
        "bcbSgs.getSeries: invalid_argument: code must be 1 to 2^53 - 1\n"
    );
    let output = run(&["ibge", "list-states", "--timeout", "-1", "--json"])?;
    let got: Value = serde_json::from_slice(&output.stdout)?;
    let message = "option timeout is not a number of seconds";
    assert_eq!(
        got,
        json!({ "error": { "kind": "invalid_argument", "function": "ibge.listStates", "message": message, "rule": "C-OPT-2" } })
    );
    Ok(())
}

#[test]
fn a_bad_base_url_fails_the_brasil_api_commands_before_any_request() -> TestResult {
    for args in [
        vec!["brasil-api", "fipe"],
        vec!["brasil-api", "ncm", "84713012"],
        vec!["brasil-api", "pix-participants"],
    ] {
        let mut words = args.clone();
        words.extend(["--base-url", "ftp://127.0.0.1:9"]);
        let output = run(&words)?;
        assert_eq!(output.status.code(), Some(1), "{args:?}");
        let stderr = String::from_utf8_lossy(&output.stderr);
        assert!(stderr.contains("invalid_argument"), "{args:?}: {stderr}");
    }
    Ok(())
}
