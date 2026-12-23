//! `brasili explain` against the library and the spec, over every shared case (DEC-360).

mod explained;

use std::collections::BTreeSet;
use std::error::Error;
use std::fs;

use brasil_interface::explain::DOMAINS;
use brasili::call::{self, Failure, Request};
use brasili::explain;
use serde_json::{Map, Value, json};

use explained::{cli_name, library_accepts, list, spec, text, values};

type TestResult = Result<(), Box<dyn Error>>;

fn contracts() -> Result<Vec<Value>, Box<dyn Error>> {
    fs::read_dir(spec().join("domains"))?
        .map(|dir| {
            Ok(serde_json::from_str(&fs::read_to_string(
                dir?.path().join("contract.json"),
            )?)?)
        })
        .collect()
}

fn report(domain: &str, args: &[String]) -> Option<Value> {
    let args: Vec<Value> = args.iter().map(|arg| json!(arg)).collect();
    explain::call(domain, &args, &Map::new()).ok()
}

/// `value` with `with` written at these positions.
fn write_at(value: &str, positions: &[Value], with: &str) -> String {
    let mut with = with.chars();
    (1_u64..)
        .zip(value.chars())
        .map(|(at, c)| {
            let here = positions.iter().any(|p| p.as_u64() == Some(at));
            here.then(|| with.next()).flatten().unwrap_or(c)
        })
        .collect()
}

fn holds(items: &[Value]) -> bool {
    items
        .iter()
        .all(|item| item.get("ok") == Some(&json!(true)))
}

/// Every domain the library judges has `isValid` or an `invalid_check_digit` error in its contract.
/// Each one is explained or listed here, whatever words its rules use.
#[test]
fn every_domain_with_a_check_digit_is_explained() -> TestResult {
    let without_check_digit = [
        "cbo",
        "cep",
        "cest",
        "cfop",
        "cid10",
        "classTrib",
        "cnae",
        "csosn",
        "cst",
        "cstIbsCbs",
        "email",
        "legalNature",
        "licensePlate",
        "nbs",
        "ncm",
        "passport",
        "phone",
        "serviceItem",
    ];
    let mut judged = BTreeSet::new();
    for contract in contracts()? {
        let functions = contract["functions"].as_object().unwrap();
        let refuses = |f: &Value| list(f, "errors").contains(&json!("invalid_check_digit"));
        if functions.contains_key("isValid") || functions.values().any(refuses) {
            judged.insert(contract["domain"].as_str().unwrap().to_owned());
        }
    }
    let names = DOMAINS.iter().map(|(name, _)| *name);
    let known = names.chain(without_check_digit).map(str::to_owned);
    assert_eq!(
        judged,
        known.collect(),
        "a new domain with a check digit goes in brasil_interface::explain::DOMAINS, one without in \
         without_check_digit"
    );
    Ok(())
}

#[test]
fn the_binary_agrees_with_the_library_on_every_case() -> TestResult {
    let values = values()?;
    assert!(values.len() > 500, "only {} values", values.len());
    let mut seen = BTreeSet::new();
    for (domain, args) in &values {
        let mut argv = vec![cli_name(domain), "--json"];
        argv.extend(args.iter().map(String::as_str));
        let (code, stdout, _) = text(&argv)?;
        let got: Value = serde_json::from_str(&stdout)?;
        let accepts = library_accepts(domain, args);
        assert_eq!(code, Some(i32::from(!accepts)), "{domain} {args:?}: {got}");
        let returns = &got["returns"];
        if returns.is_null() {
            assert!(got["error"]["kind"].is_string(), "{got}");
        } else {
            assert_eq!(returns["valid"], accepts, "{domain} {args:?}");
            let all = holds(list(returns, "checkDigits")) && holds(list(returns, "rules"));
            assert_eq!(all, accepts, "{domain} {args:?}: {returns}");
            seen.insert(domain.as_str());
        }
    }
    assert_eq!(seen.len(), DOMAINS.len(), "{seen:?}");
    Ok(())
}

/// The rule an error carries is the one `explain` says fails, or the rule of its own error.
#[test]
fn the_failing_rules_are_those_of_the_errors() -> TestResult {
    let mut compared = BTreeSet::new();
    let options = Map::new();
    for (domain, args) in values()? {
        let args: Vec<Value> = args.iter().map(|arg| json!(arg)).collect();
        let explained = explain::call(&domain, &args, &options);
        for op in ["getInfo", "parse"] {
            let id = format!("{domain}.{op}");
            let outcome = call::run(&Request {
                id: &id,
                args: &args,
                options: &options,
            });
            let Err(Failure::Library { kind, rule, .. }) = outcome else {
                continue;
            };
            // A payment line has the wrong length only for this function.
            if rule == "boleto.R15" {
                continue;
            }
            match &explained {
                // The state comes before the value, and `parse` takes the states with no check digit.
                Err(Failure::Library {
                    kind: "unsupported",
                    ..
                }) => continue,
                Err(Failure::Library { rule: own, .. }) => assert_eq!(*own, rule, "{id} {args:?}"),
                Err(other) => panic!("{id} {args:?}: {other:?}"),
                // `getInfo` has rules of its own, such as the due date of a boleto.
                Ok(report) if report["valid"] == true => {
                    assert_ne!(kind, "invalid_check_digit", "{id} {args:?}");
                    continue;
                }
                Ok(report) => {
                    let items = ["checkDigits", "rules"]
                        .map(|key| list(report, key))
                        .concat();
                    let fails = |i: &Value| i["ok"] == false && i["rule"] == rule;
                    assert!(items.iter().any(fails), "{id} {args:?}: {rule}");
                }
            }
            compared.insert((domain.clone(), kind));
        }
    }
    let digits = compared
        .iter()
        .filter(|(_, kind)| *kind == "invalid_check_digit");
    assert_eq!(digits.count(), 12, "{compared:?}");
    Ok(())
}

/// Writing the expected digits gives a value the library accepts, and any other digit one it
/// refuses. The expected digit is judged by `isValid`, not by the explanation.
#[test]
fn the_expected_digits_are_the_ones_the_library_accepts() -> TestResult {
    for (domain, args) in values()? {
        let Some(mut now) = report(&domain, &args) else {
            continue;
        };
        let with = |value: String| {
            let mut args = args.clone();
            args[0] = value;
            args
        };
        // A digit can depend on the one before it, so the last one settles after the others.
        for _ in 0..6 {
            for i in 0..list(&now, "checkDigits").len() {
                let check = &now["checkDigits"][i];
                if let Some(expected) = check["expected"].as_str() {
                    let value = now["value"].as_str().unwrap();
                    let fixed = write_at(value, list(check, "positions"), expected);
                    now =
                        report(&domain, &with(fixed)).ok_or("a fixed value has the same shape")?;
                }
            }
        }
        let checks = list(&now, "checkDigits");
        let value = now["value"].as_str().unwrap();
        let fixable = checks.iter().all(|check| !check["expected"].is_null());
        if !fixable || checks.is_empty() {
            continue;
        }
        assert!(holds(checks), "{domain}: {now}");
        let good = holds(list(&now, "rules"));
        assert_eq!(
            library_accepts(&domain, &with(value.to_owned())),
            good,
            "{domain} {value}"
        );
        for check in checks {
            let accepted = list(check, "accepted");
            let positions = list(check, "positions");
            let others: Vec<String> = match positions.len() {
                1 => (0..10).map(|n| n.to_string()).collect(),
                2 => (0..100).map(|n| format!("{n:02}")).collect(),
                _ => vec!["0000".to_owned()],
            };
            for other in others {
                if accepted.contains(&json!(other)) {
                    continue;
                }
                let bad = write_at(value, positions, &other);
                assert!(
                    !library_accepts(&domain, &with(bad.clone())),
                    "{domain} {bad}"
                );
            }
            for also in accepted.iter().filter_map(Value::as_str) {
                let also = write_at(value, positions, also);
                // Another digit may read this one, so only a lone check digit is judged alone.
                if checks.len() == 1 {
                    assert_eq!(
                        library_accepts(&domain, &with(also.clone())),
                        good,
                        "{also}"
                    );
                }
            }
        }
    }
    Ok(())
}

/// The arithmetic printed is right, and every rule id is one of the spec.
#[test]
fn the_steps_add_up_and_cite_the_spec() -> TestResult {
    let rules: BTreeSet<String> = contracts()?
        .iter()
        .flat_map(|contract| list(contract, "rules"))
        .filter_map(|rule| rule["id"].as_str().map(str::to_owned))
        .collect();
    let cited = |item: &Value| assert!(rules.contains(item["rule"].as_str().unwrap()), "{item}");
    let int = |item: &Value, key: &str| item[key].as_u64().unwrap();
    for (domain, args) in values()? {
        let Some(report) = report(&domain, &args) else {
            continue;
        };
        for key in ["rules", "limits", "checkDigits"] {
            list(&report, key).iter().for_each(cited);
        }
        for check in list(&report, "checkDigits") {
            for step in list(check, "steps") {
                cited(step);
                let inputs = list(step, "inputs");
                for input in inputs {
                    let c = input["char"].as_str().unwrap();
                    if step["kind"] != "crc16" && c.parse::<u64>().is_ok() {
                        assert_eq!(int(input, "value").to_string(), c, "{step}");
                    }
                }
                match step["kind"].as_str().unwrap() {
                    "sum" => {
                        for i in inputs {
                            assert_eq!(int(i, "product"), int(i, "value") * int(i, "weight"));
                        }
                        let sum: u64 = inputs.iter().map(|i| int(i, "added")).sum();
                        assert_eq!(int(step, "sum"), sum, "{step}");
                    }
                    "remainder" => {
                        assert_eq!(
                            int(step, "remainder"),
                            int(step, "of") % int(step, "modulus")
                        );
                    }
                    "mod97" => {
                        let number: u128 = step["number"].as_str().unwrap().parse()?;
                        assert_eq!(u128::from(int(step, "remainder")), number % 97, "{step}");
                    }
                    "crc16" => assert_eq!(step["crc"], check["expected"], "{step}"),
                    kind => assert_eq!(kind, "note", "{step}"),
                }
            }
        }
    }
    Ok(())
}

/// The weighted sums a descriptor gives for a value (contract-format section 4).
fn weighted_sums(descriptor: &Value, value: &str) -> Vec<Value> {
    match descriptor.get("type").and_then(Value::as_str) {
        Some("weighted-sum") => vec![descriptor.clone()],
        Some("select") => {
            let (Some(on), Some(cases)) = (descriptor.get("on"), descriptor.get("cases")) else {
                return Vec::new();
            };
            let key = if on.get("length").is_some() {
                value.len().to_string()
            } else {
                let positions = list(on, "positions");
                let chars = (1_u64..).zip(value.chars());
                chars
                    .filter(|(at, _)| positions.contains(&json!(at)))
                    .map(|(_, c)| c)
                    .collect()
            };
            let selected = list(cases, &key).iter();
            selected.flat_map(|d| weighted_sums(d, value)).collect()
        }
        _ => Vec::new(),
    }
}

/// Where the spec has the weights as data, the steps have the same positions, weights and modulus.
#[test]
fn the_weights_are_those_of_the_spec() -> TestResult {
    let mut compared = BTreeSet::new();
    for contract in contracts()? {
        let name = contract["domain"].as_str().unwrap();
        for (domain, args) in values()?.into_iter().filter(|(domain, _)| domain == name) {
            let Some(report) = report(&domain, &args) else {
                continue;
            };
            let value = report["value"].as_str().unwrap();
            for rule in list(&contract, "rules") {
                for want in weighted_sums(&rule["descriptor"], value) {
                    let check = list(&report, "checkDigits")
                        .iter()
                        .find(|check| check["positions"] == json!([want["target"]]))
                        .ok_or_else(|| format!("{}: {want}", rule["id"]))?;
                    let step = |kind: &str| {
                        let mut steps = list(check, "steps").iter();
                        steps.find(|s| s["kind"] == kind).cloned().unwrap()
                    };
                    let sum = step("sum");
                    let of = |key: &str| -> Vec<Value> {
                        let inputs = list(&sum, "inputs").iter();
                        inputs.map(|input| input[key].clone()).collect()
                    };
                    assert_eq!(json!(of("position")), want["inputs"], "{}", rule["id"]);
                    assert_eq!(json!(of("weight")), want["weights"], "{}", rule["id"]);
                    assert_eq!(step("remainder")["modulus"], want["modulus"]);
                    compared.insert(rule["id"].to_string());
                }
            }
        }
    }
    assert!(compared.len() > 12, "{compared:?}");
    Ok(())
}

#[test]
fn the_exceptions_of_the_hard_domains_are_named() -> TestResult {
    let mut wanted = BTreeSet::from([
        ("cnh", "and sets a discount of 2 on DV2"),
        ("cnh", "discount from DV1: "),
        ("boleto", "a remainder of 0, 1 or 10 gives 1"),
        ("cns", "a remainder of 1 adds 2 to the sum: "),
        ("cns", "a provisional number has no check digit of its own"),
        ("vin", "10 is written X"),
        ("rg", "11 - 1 = 10, written X"),
        ("rg", "11 - 0 = 11, written 0"),
        ("voterId", "in SP and MG (01, 02) 0 gives 1"),
        ("voterId", "permissive mode also takes 0"),
        ("legalProcess", "it must be 1"),
        ("gtin", "a remainder of 0 gives 0"),
    ]);
    for (domain, args) in values()? {
        if let Some(report) = report(&domain, &args) {
            let report = report.to_string();
            wanted.retain(|(name, text)| *name != domain || !report.contains(text));
        }
    }
    assert!(wanted.is_empty(), "no shared case shows {wanted:?}");
    Ok(())
}
