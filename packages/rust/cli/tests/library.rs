//! The generated dispatch refuses what the types of the library rule out. The checks come from the
//! command table, so a new function is covered without a new test.

use std::error::Error;

use brasili::call::{self, Failure, Request};
use brasili::generated::{self, COMMANDS, CommandSpec, Kind};
use serde_json::{Map, Value, json};

type TestResult = Result<(), Box<dyn Error>>;

/// A value of a kind. The library may still refuse it, but the dispatch takes it.
fn right(kind: Kind) -> Value {
    match kind {
        Kind::Text => json!("x"),
        Kind::Int => json!(1),
        Kind::Record => json!({ "pixKey": "k", "merchantName": "n", "merchantCity": "c" }),
        Kind::Flag | Kind::Unset => json!(true),
    }
}

fn refusal(id: &str, args: &[Value], options: &Value) -> Result<String, Box<dyn Error>> {
    let options = options.as_object().ok_or("options")?;
    match call::run(&Request { id, args, options }) {
        Err(Failure::Request {
            function, message, ..
        }) => {
            assert_eq!(function, id);
            Ok(message)
        }
        other => Err(format!("{id} {args:?} {options:?}: {other:?}").into()),
    }
}

fn right_args(command: &CommandSpec) -> Vec<Value> {
    command
        .params
        .iter()
        .map(|(_, kind)| right(*kind))
        .collect()
}

#[test]
fn an_argument_of_the_wrong_type_is_refused() -> TestResult {
    for command in COMMANDS.iter().copied().flatten() {
        for i in 0..command.params.len() {
            let mut args = right_args(command);
            args[i] = json!([]);
            let message = refusal(command.id, &args, &json!({}))?;
            assert!(message.starts_with(&format!("argument {i} is not")));
        }
        let mut args = right_args(command);
        args.push(json!("x"));
        let message = refusal(command.id, &args, &json!({}))?;
        assert!(message.starts_with("args must be ["), "{message}");
    }
    Ok(())
}

#[test]
fn an_option_of_the_wrong_type_is_refused() -> TestResult {
    for command in COMMANDS.iter().copied().flatten() {
        let args = right_args(command);
        for option in command.options {
            let name = option.json;
            let message = refusal(command.id, &args, &json!({ name: [] }))?;
            assert!(message.starts_with(&format!("option {name} is not")));
            if !option.choices.is_empty() {
                let message = refusal(command.id, &args, &json!({ name: "nope" }))?;
                assert_eq!(message, format!("option {name} cannot be nope"));
            }
        }
        let message = refusal(command.id, &args, &json!({ "nope": 1 }))?;
        assert_eq!(message, "option nope is unknown");
    }
    Ok(())
}

#[test]
fn a_record_takes_its_own_fields_only() -> TestResult {
    let good = json!({ "pixKey": "k", "merchantName": "n", "merchantCity": "c" });
    for (field, value, want) in [
        ("nope", json!("x"), "unknown field nope"),
        ("pixKey", json!(null), "missing field pixKey"),
        (
            "merchantName",
            json!(1),
            "field merchantName is not a string",
        ),
        (
            "merchantCity",
            json!(1),
            "field merchantCity is not a string",
        ),
        ("amount", json!(1), "field amount is not a string"),
        ("txid", json!(1), "field txid is not a string"),
        ("description", json!(1), "field description is not a string"),
    ] {
        let mut record = good.as_object().cloned().ok_or("record")?;
        record.insert(field.to_owned(), value);
        let message = refusal("pixCode.build", &[json!(record)], &json!({}))?;
        assert_eq!(message, want);
    }
    Ok(())
}

#[test]
fn an_unknown_function_is_refused() -> TestResult {
    for id in ["", "cpf", "nope.isValid", "cpf.nope"] {
        assert_eq!(
            refusal(id, &[], &json!({}))?,
            format!("unknown function {id}")
        );
    }
    // The generated dispatch checks too, domain by domain.
    let options = &Map::new();
    let domains = COMMANDS
        .iter()
        .copied()
        .flatten()
        .map(|c| format!("{}.nope", c.domain));
    for id in domains.chain(["nope".to_owned()]) {
        let request = Request {
            id: &id,
            args: &[],
            options,
        };
        assert!(matches!(
            generated::call(&request),
            Err(Failure::Request { .. })
        ));
    }
    Ok(())
}

/// A count or a year that JSON writes past i64, or as -0, reaches the library as the other languages see it.
#[test]
fn a_whole_number_past_i64_and_minus_zero_are_judged_like_the_other_languages() -> TestResult {
    let options = Map::new();
    let huge: Value = serde_json::from_str("18446744073709551615")?;
    let past_i64: Value = serde_json::from_str("9223372036854775808")?;
    let over_u64: Value = serde_json::from_str("18446744073709551616")?;
    let below_i64: Value = serde_json::from_str("-9223372036854775809")?;
    let minus_zero: Value = serde_json::from_str("-0")?;
    let day = json!("2026-12-24");
    for n in [huge, past_i64, over_u64] {
        let args = [day.clone(), n];
        let err = call::run(&Request {
            id: "date.addBusinessDays",
            args: &args,
            options: &options,
        });
        assert!(
            matches!(
                err,
                Err(Failure::Library {
                    kind: "out_of_range",
                    ..
                })
            ),
            "a count past i64 is out_of_range"
        );
    }
    let args = [day.clone(), below_i64];
    let err = call::run(&Request {
        id: "date.addBusinessDays",
        args: &args,
        options: &options,
    });
    assert!(
        matches!(
            err,
            Err(Failure::Library {
                kind: "invalid_argument",
                ..
            })
        ),
        "a count below i64 is invalid_argument"
    );
    let args = [day, minus_zero.clone()];
    let same = call::run(&Request {
        id: "date.addBusinessDays",
        args: &args,
        options: &options,
    });
    assert_eq!(same.expect("-0 is 0"), json!("2026-12-24"));
    for year in [minus_zero, serde_json::from_str("18446744073709551616")?] {
        let args = [year];
        let err = call::run(&Request {
            id: "date.getHolidays",
            args: &args,
            options: &options,
        });
        assert!(
            matches!(
                err,
                Err(Failure::Library {
                    kind: "invalid_argument",
                    ..
                })
            ),
            "a year past i64 is invalid_argument"
        );
    }
    Ok(())
}

/// A float inside the i64 range is not a whole number the reader takes: it is refused as before, since
/// what a float count means is still open.
#[test]
fn a_float_inside_the_i64_range_is_refused_as_a_request() -> TestResult {
    refusal(
        "date.addBusinessDays",
        &[json!("2026-12-24"), json!(2.0)],
        &json!({}),
    )?;
    Ok(())
}

/// Every `generate` answers with a value. When the domain's `isValid` takes one argument, that
/// value passes it. Domains whose `isValid` takes a UF (ie, rg) are not checked here.
#[test]
fn every_generate_answers_with_a_value_its_one_argument_is_valid_accepts() -> TestResult {
    let options = Map::new();
    for command in COMMANDS
        .iter()
        .copied()
        .flatten()
        .filter(|c| c.op == "generate")
    {
        let value = call::run(&Request {
            id: command.id,
            args: &[],
            options: &options,
        })
        .map_err(|e| format!("{}: {e:?}", command.id))?;
        assert!(!value.is_null(), "{}", command.id);
        let is_valid = format!("{}.isValid", command.domain);
        let one_arg = COMMANDS
            .iter()
            .copied()
            .flatten()
            .any(|c| c.id == is_valid && c.params.len() == 1);
        if !one_arg {
            continue;
        }
        let args = [value];
        let verdict = call::run(&Request {
            id: &is_valid,
            args: &args,
            options: &options,
        })
        .map_err(|e| format!("{is_valid}: {e:?}"))?;
        assert_eq!(verdict, json!(true), "{}", command.id);
    }
    Ok(())
}
