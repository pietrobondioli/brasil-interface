//! What `brasili explain` prints, its exit codes, and the op `explain` of the MCP tool `inspect`.

mod explained;

use std::error::Error;
use std::io::{BufRead, BufReader, Write};
use std::process::{Command, Stdio};

use brasil_interface::explain::{DOMAINS, Explain};
use serde_json::{Value, json};

use explained::{cli_name, library_accepts, list, text, values};

type TestResult = Result<(), Box<dyn Error>>;

#[test]
fn a_cnpj_with_letters_is_written_step_by_step() -> TestResult {
    let (code, stdout, _) = text(&["cnpj", "12.abc.345/01DE-35"])?;
    let want = "\
cnpj 12ABC34501DE35

Check digit at position 13
  cnpj.R4          a letter counts as its ASCII code minus 48 (A = 17, Z = 42)
  cnpj.R5          each value times its weight
    position     1    2    3    4    5    6    7    8    9   10   11   12
    character    1    2    A    B    C    3    4    5    0    1    D    E
    value        1    2   17   18   19    3    4    5    0    1   20   21
    weight       5    4    3    2    9    8    7    6    5    4    3    2
    product      5    8   51   36  171   24   28   30    0    4   60   42

  cnpj.R5          sum = 459
  cnpj.R5          459 mod 11 = 8
  cnpj.R5          11 - 8 = 3
  cnpj.R5          expected 3, found 3: ok
";
    assert!(stdout.starts_with(want), "{stdout}");
    assert!(stdout.ends_with("\nvalid\n"), "{stdout}");
    assert_eq!(code, Some(0));
    Ok(())
}

/// Lines the plain text of a value must have, and its exit code.
#[test]
fn the_text_names_what_each_rule_does() -> TestResult {
    let cases: &[(&[&str], i32, &[&str])] = &[
        (
            &["cnpj", "12ABC34501DE95"],
            1,
            &[
                "cnpj.R5          expected 3, found 9: WRONG",
                "cnpj.R6          position 13 is read as written, and it is wrong",
                "Known limit\n  cnpj.R13 ",
                "\nnot valid\n",
            ],
        ),
        (
            &["cpf", "00000000000"],
            1,
            &[
                "cpf.R3           a remainder of 0 or 1 gives 0",
                "cpf.R5           the digits are not all the same: FAILS",
            ],
        ),
        (
            &["pix-key", "pix@example.com"],
            0,
            &["This value has no check digit.\n\nvalid\n"],
        ),
        (
            &["credit-card", "5555555555554444"],
            0,
            &[
                "a product above 9 as the sum of its digits",
                "    product     10    5   10 ",
                "    its digits   1    5    1 ",
                "creditCard.R3    expected 4, found 4: ok",
            ],
        ),
        (
            &["certidao", "970000.2.0000042-98"],
            0,
            &[
                "Check digits at positions 15 to 16",
                "97000020000042",
                "mod 97 = 0",
                "certidao.R4      98 - 0 = 98",
            ],
        ),
        (
            &["ie", "110.042.490.114", "sp"],
            0,
            &[
                "ie.R3            164 mod 11 = 10",
                "ie.R3            10 gives 0",
            ],
        ),
        (
            &["pis", "00000000000"],
            1,
            &["pis.R6           the digits are not all the same: FAILS"],
        ),
        (
            &["gtin", "7891000315507"],
            0,
            &[
                "gtin.R3          10 - ",
                "gtin.R3          expected 7, found 7: ok",
            ],
        ),
        (
            &[
                "boleto",
                "00190.50095 40144.816069 06809.350314 3 37370000000100",
            ],
            0,
            &["boleto.R4        expected 3, found 3: ok"],
        ),
    ];
    for (args, exit, lines) in cases {
        let (code, stdout, _) = text(args)?;
        for line in *lines {
            assert!(stdout.contains(line), "{line:?} is not in\n{stdout}");
        }
        assert_eq!(code, Some(*exit), "{stdout}");
    }
    Ok(())
}

#[test]
fn the_text_of_every_domain_ends_in_its_verdict() -> TestResult {
    for (name, explain) in DOMAINS {
        let mut values = values()?.into_iter();
        let (_, args) = values
            .find(|(domain, args)| domain == name && library_accepts(domain, args))
            .ok_or(*name)?;
        let mut words = vec![cli_name(name)];
        words.extend(args.iter().map(String::as_str));
        let (code, stdout, stderr) = text(&words)?;
        assert_eq!((code, stderr.as_str()), (Some(0), ""), "{explain:?}");
        assert!(stdout.starts_with(&format!("{name} ")), "{stdout}");
        let verdict = if *name == "vin" {
            "\nvalid in strict mode\n"
        } else {
            "\nvalid\n"
        };
        assert!(stdout.ends_with(verdict), "{stdout}");
        // The first line has the value, which can be long.
        assert!(
            stdout.lines().skip(1).all(|l| l.chars().count() <= 100),
            "{stdout}"
        );
    }
    Ok(())
}

/// `isValid` is permissive for a VIN and takes a wrong check digit, so the mode is always named.
#[test]
fn a_vin_names_its_mode() -> TestResult {
    let vin = "SGZCZ43D13S812715";
    let (code, stdout, _) = text(&["vin", vin])?;
    let header = "vin SGZCZ43D13S812715\n  vin.R9           strict mode: isValid is permissive by \
                  default and does not check the digit\n\n";
    assert!(stdout.starts_with(header), "{stdout}");
    assert!(stdout.ends_with("\nnot valid in strict mode\n"), "{stdout}");
    assert_eq!(code, Some(1));
    let is_valid = |mode: &[&str]| -> Result<Vec<u8>, Box<dyn Error>> {
        let out = Command::new(env!("CARGO_BIN_EXE_brasili"))
            .args(["vin", "is-valid", vin])
            .args(mode)
            .output()?;
        Ok(out.stdout)
    };
    assert_eq!(is_valid(&[])?, b"true\n");
    assert_eq!(is_valid(&["--mode", "strict"])?, b"false\n");

    let mode = |args: &[&str]| -> Result<Value, Box<dyn Error>> {
        let (_, stdout, _) = text(args)?;
        Ok(serde_json::from_str::<Value>(&stdout)?["returns"]["mode"].clone())
    };
    assert_eq!(mode(&["vin", vin, "--json"])?["name"], "strict");
    assert_eq!(mode(&["cpf", "00000000000", "--json"])?, Value::Null);
    Ok(())
}

#[test]
fn a_provisional_cns_is_checked_as_a_whole() -> TestResult {
    let (_, args) = values()?
        .into_iter()
        .find(|(domain, args)| {
            domain == "cns" && args[0].starts_with('7') && library_accepts(domain, args)
        })
        .ok_or("a provisional cns")?;
    let (code, stdout, _) = text(&["cns", &args[0]])?;
    assert!(stdout.contains("\nWhole number\n"), "{stdout}");
    assert!(stdout.contains("  cns.R7           ok\n"), "{stdout}");
    assert_eq!(code, Some(0));
    let (_, stdout, _) = text(&["cns", &args[0], "--json"])?;
    let report: Value = serde_json::from_str(&stdout)?;
    let check = &report["returns"]["checkDigits"][0];
    assert_eq!(
        (&check["expected"], &check["found"]),
        (&json!(null), &json!(null))
    );
    Ok(())
}

#[test]
fn a_value_of_the_wrong_form_prints_the_library_error() -> TestResult {
    let error = "cpf.explain: invalid_input: wrong length or characters\n";
    assert_eq!(
        text(&["cpf", "123"])?,
        (Some(1), String::new(), error.to_owned())
    );
    let (code, stdout, stderr) = text(&["rg", "1234567890", "RS", "--json"])?;
    let got: Value = serde_json::from_str(&stdout)?;
    assert_eq!(got["error"]["kind"], "unsupported");
    assert_eq!((code, stderr.as_str()), (Some(1), ""));
    Ok(())
}

#[test]
fn a_domain_without_a_check_digit_exits_2_with_the_list() -> TestResult {
    for name in ["bank", "nope"] {
        let (code, _, stderr) = text(&[name, "1"])?;
        assert_eq!(code, Some(2));
        assert!(
            stderr.contains("possible values: boleto, caepf"),
            "{stderr}"
        );
        assert!(stderr.contains("voter-id"), "{stderr}");
    }
    let (code, _, stderr) = text(&["ie", "110042490114"])?;
    assert_eq!(code, Some(2));
    assert!(stderr.contains("<uf>"), "{stderr}");
    let (code, _, stderr) = text(&["cpf", "17286809725", "SP"])?;
    assert_eq!(code, Some(2));
    assert!(stderr.contains("cpf takes no state"), "{stderr}");
    Ok(())
}

/// One request to `brasili mcp`: its result.
fn mcp(method: &str, params: &Value) -> Result<Value, Box<dyn Error>> {
    let mut child = Command::new(env!("CARGO_BIN_EXE_brasili"))
        .arg("mcp")
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .spawn()?;
    let mut stdin = child.stdin.take().ok_or("stdin")?;
    let request = json!({ "jsonrpc": "2.0", "id": 1, "method": method, "params": params });
    writeln!(stdin, "{request}")?;
    let mut line = String::new();
    BufReader::new(child.stdout.take().ok_or("stdout")?).read_line(&mut line)?;
    drop(stdin);
    child.wait()?;
    let reply: Value = serde_json::from_str(&line)?;
    Ok(reply.get("result").cloned().ok_or(line)?)
}

/// What a request of protocol `2026-07-28` carries instead of a handshake.
fn meta() -> Value {
    json!({
        "io.modelcontextprotocol/protocolVersion": "2026-07-28",
        "io.modelcontextprotocol/clientCapabilities": {},
    })
}

/// `isError` and `structuredContent` of an `inspect` call.
fn inspect(arguments: &Value) -> Result<(Value, Value), Box<dyn Error>> {
    let params = json!({ "name": "inspect", "arguments": arguments, "_meta": meta() });
    let result = mcp("tools/call", &params)?;
    let field = |key: &str| result.get(key).cloned().unwrap_or_default();
    Ok((field("isError"), field("structuredContent")))
}

#[test]
fn the_mcp_tool_inspect_explains() -> TestResult {
    let call = |domain: &str, args: &Value| {
        inspect(&json!({ "domain": domain, "op": "explain", "args": args }))
    };
    let (is_error, report) = call("cnpj", &json!(["12ABC34501DE36"]))?;
    assert_eq!(
        (&is_error, &report["valid"]),
        (&json!(false), &json!(false))
    );
    assert_eq!(report["checkDigits"][1]["expected"], "5");
    let (_, report) = call("ie", &json!(["110042490114", "SP"]))?;
    assert_eq!(report["valid"], true);
    for (domain, args, kind) in [
        ("cpf", json!(["123"]), "invalid_input"),
        ("bank", json!(["1"]), "invalid_argument"),
        ("cpf", json!([1]), "invalid_argument"),
        ("ie", json!(["110042490114"]), "invalid_argument"),
    ] {
        let (is_error, content) = call(domain, &args)?;
        assert_eq!(
            (&is_error, &content["error"]["kind"]),
            (&json!(true), &json!(kind))
        );
    }
    let (is_error, _) = inspect(&json!({
        "domain": "cpf", "op": "explain", "args": ["1"], "options": { "x": 1 }
    }))?;
    assert_eq!(is_error, true);
    Ok(())
}

/// A CNS whose first digit is wrong has check digits, so the text does not say it has none. Its
/// rule line says what failed.
#[test]
fn a_value_that_fails_without_a_check_digit_says_what_failed() -> TestResult {
    let (code, stdout, _) = text(&["cns", "312345678901234"])?;
    assert_eq!(code, Some(1));
    assert!(!stdout.contains("no check digit"), "{stdout}");
    assert!(stdout.contains("cns.R3"), "{stdout}");
    assert!(stdout.contains("FAILS"), "{stdout}");
    assert!(stdout.ends_with("\nnot valid\n"), "{stdout}");
    Ok(())
}

/// `null` as options is not given (DEC-334), and a domain that is no spec domain names no function.
#[test]
fn a_null_options_is_not_given_and_an_unknown_domain_has_no_explain() -> TestResult {
    let (is_error, value) = inspect(&json!({
        "domain": "cpf", "op": "explain", "args": ["17286809725"], "options": null
    }))?;
    assert_eq!(is_error, json!(false));
    assert_eq!(value["valid"], true);
    let (is_error, error) = inspect(&json!({ "domain": "nope", "op": "explain", "args": ["x"] }))?;
    assert_eq!(is_error, json!(true));
    assert_eq!(
        error["error"]["message"],
        "no function nope.explain for this tool"
    );
    Ok(())
}

#[test]
fn the_mcp_schemas_list_the_domains() -> TestResult {
    let tools = mcp("tools/list", &json!({ "_meta": meta() }))?;
    let inspect = list(&tools, "tools")
        .iter()
        .find(|tool| tool["name"] == "inspect")
        .ok_or("inspect")?;
    let explains = |args: u64| {
        let variants = list(&inspect["inputSchema"], "oneOf").iter();
        variants
            .filter(|v| v["properties"]["op"]["const"] == "explain")
            .find(|v| v["properties"]["args"]["minItems"] == args)
            .map(|v| v["properties"]["domain"]["enum"].clone())
    };
    let names = |with_uf: bool| -> Vec<&str> {
        let domains = DOMAINS.iter();
        domains
            .filter(|(_, explain)| matches!(explain, Explain::ValueAndUf(_)) == with_uf)
            .map(|(name, _)| *name)
            .collect()
    };
    assert_eq!(explains(1), Some(json!(names(false))));
    assert_eq!(explains(2), Some(json!(names(true))));
    let description = inspect["description"].as_str().unwrap();
    assert!(description.contains(&format!("Domains: {}.", names(false).join(", "))));
    Ok(())
}

/// A mod 97 step prints the remainder after each digit, one row per line of values.
#[test]
fn an_iban_shows_the_remainder_after_each_digit() -> TestResult {
    let (code, stdout, _) = text(&["iban", "BR1800360305000010009795493C1"])?;
    for row in [
        "    remainder    0    0    3   36   69   14   43   47   82   44   52   35   60   18",
        "    remainder   83   54   64   65   77   96   91   46   75   43   43   43   59    8",
        "    remainder   80",
    ] {
        assert!(stdout.lines().any(|line| line == row), "{row}\n{stdout}");
    }
    assert_eq!(code, Some(0));
    Ok(())
}
