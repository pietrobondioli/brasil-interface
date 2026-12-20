//! `brasili`: the brasil-interface command line and its MCP server. The commands are built from
//! the table in `generated.rs`, so the names and help text come from the spec.

mod call;
mod generated;
mod mcp;

use std::io::{self, BufRead};
use std::process::ExitCode;

use brasil_interface::Error;
use brasil_interface_apis::ibge;
use clap::builder::PossibleValuesParser;
use clap::{Arg, ArgAction, ArgMatches, Command};
use generated::{API_OPS, ApiOp, COMMANDS, CommandSpec, DOMAINS};
use serde_json::{Map, Value, json};

const USAGE: u8 = 2;
const FAILED: u8 = 1;

fn main() -> ExitCode {
    let matches = cli().get_matches();
    let json = matches.get_flag("json");
    match matches.subcommand() {
        Some(("api", sub)) => run_api(sub),
        Some(("mcp", sub)) => run_mcp(sub),
        Some((domain, sub)) => run_command(domain, sub, json),
        None => ExitCode::from(USAGE),
    }
}

fn cli() -> Command {
    let mut root = Command::new("brasili")
        .about("Brazilian document checks, formats and test data, from one spec")
        .subcommand_required(true)
        .arg_required_else_help(true)
        .arg(
            Arg::new("json")
                .long("json")
                .global(true)
                .action(ArgAction::SetTrue)
                .help("Print the result as JSON"),
        );
    for domain in DOMAINS {
        let mut group = Command::new(domain.cli_domain)
            .about(domain.summary)
            .subcommand_required(true);
        for command in COMMANDS
            .iter()
            .filter(|c| c.cli_domain == domain.cli_domain)
        {
            group = group.subcommand(operation(command));
        }
        root = root.subcommand(group);
    }
    root.subcommand(api_group()).subcommand(
        Command::new("mcp")
            .about("Serve the MCP tools over stdio")
            .arg(
                Arg::new("allow-network")
                    .long("allow-network")
                    .action(ArgAction::SetTrue)
                    .help("Also offer the api_call tool, which makes network requests"),
            ),
    )
}

fn operation(command: &CommandSpec) -> Command {
    let mut cmd = Command::new(command.cli_op)
        .about(command.summary)
        .long_about(command.help);
    if command.takes_value {
        cmd = cmd.arg(
            Arg::new("value")
                .value_name("VALUE")
                .required(true)
                .allow_hyphen_values(true)
                .help("The value to use, or - to read one value per line from stdin"),
        );
    }
    for option in command.options {
        let arg = Arg::new(option.cli).long(option.cli);
        cmd = cmd.arg(if option.choices.is_empty() {
            arg.action(ArgAction::SetTrue)
        } else {
            arg.value_parser(PossibleValuesParser::new(option.choices))
                .help(format!(
                    "One of the allowed values; default {}",
                    option.default
                ))
        });
    }
    cmd
}

fn api_group() -> Command {
    let mut group = Command::new("api")
        .about("Call the public Brazilian APIs (network); prints JSON")
        .subcommand_required(true);
    let mut apis: Vec<&str> = Vec::new();
    for op in API_OPS {
        if !apis.contains(&op.api) {
            apis.push(op.api);
        }
    }
    for api in apis {
        let mut sub = Command::new(api).subcommand_required(true);
        for op in API_OPS.iter().filter(|o| o.api == api) {
            sub = sub.subcommand(api_operation(op));
        }
        group = group.subcommand(sub);
    }
    group
}

fn api_operation(op: &ApiOp) -> Command {
    let mut cmd = Command::new(op.cli_op).about(op.help).arg(
        Arg::new("base-url")
            .long("base-url")
            .value_name("URL")
            .help(format!("API base URL; default {}", ibge::BASE_URL)),
    );
    for arg in op.args {
        cmd = cmd.arg(Arg::new(*arg).required(true));
    }
    cmd
}

/// Spec function from a command line: `<domain> <op> [VALUE] [options]`.
fn run_command(domain: &str, sub: &ArgMatches, json: bool) -> ExitCode {
    let Some((op, args)) = sub.subcommand() else {
        return ExitCode::from(USAGE);
    };
    let Some(command) = COMMANDS
        .iter()
        .find(|c| c.cli_domain == domain && c.cli_op == op)
    else {
        return ExitCode::from(USAGE);
    };
    let mut options = Map::new();
    for option in command.options {
        if option.choices.is_empty() {
            if args.get_flag(option.cli) {
                options.insert(option.json.to_owned(), Value::Bool(true));
            }
        } else if let Some(choice) = args.get_one::<String>(option.cli) {
            options.insert(option.json.to_owned(), Value::String(choice.clone()));
        }
    }
    let value = if command.takes_value {
        args.get_one::<String>("value").map_or("", String::as_str)
    } else {
        ""
    };
    if command.takes_value && value == "-" {
        return batch(command, &options, json);
    }
    let outcome = call::invoke(command.id, value, &options);
    let text = result_line(&outcome, json);
    if outcome.is_ok() || json {
        println!("{text}");
    } else {
        eprintln!("{text}");
    }
    exit_code(outcome.is_err())
}

/// `-` as the value: one result line per input line, exit 1 if any line failed.
fn batch(command: &CommandSpec, options: &Map<String, Value>, json: bool) -> ExitCode {
    let mut failed = false;
    for line in io::stdin().lock().lines() {
        let value = match line {
            Ok(value) => value,
            Err(error) => {
                eprintln!("brasili: cannot read stdin: {error}");
                return ExitCode::from(FAILED);
            }
        };
        let outcome = call::invoke(command.id, &value, options);
        failed |= outcome.is_err();
        println!("{}", result_line(&outcome, json));
    }
    exit_code(failed)
}

/// The result of one call as text. Plain: the value, or `function: kind: message`.
/// JSON: `{"returns": ...}` or `{"error": {"kind", "function", "message"}}`.
fn result_line(outcome: &Result<Value, Error>, json: bool) -> String {
    match (outcome, json) {
        (Ok(value), false) => match value {
            Value::String(text) => text.clone(),
            other => other.to_string(),
        },
        (Ok(value), true) => json!({ "returns": value }).to_string(),
        (Err(error), false) => {
            format!(
                "{}: {}: {}",
                error.function(),
                error.kind(),
                error.message()
            )
        }
        (Err(error), true) => json!({
            "error": {
                "kind": error.kind(),
                "function": error.function(),
                "message": error.message(),
            }
        })
        .to_string(),
    }
}

/// `brasili api <api> <op> <ARGS...> [--base-url URL]`. Always prints JSON.
fn run_api(sub: &ArgMatches) -> ExitCode {
    let Some((api, api_sub)) = sub.subcommand() else {
        return ExitCode::from(USAGE);
    };
    let Some((op, args)) = api_sub.subcommand() else {
        return ExitCode::from(USAGE);
    };
    let Some(spec) = API_OPS.iter().find(|o| o.api == api && o.cli_op == op) else {
        return ExitCode::from(USAGE);
    };
    let mut arguments = Map::new();
    for name in spec.args {
        if let Some(value) = args.get_one::<String>(name) {
            arguments.insert((*name).to_owned(), Value::String(value.clone()));
        }
    }
    let base_url = args.get_one::<String>("base-url").map(String::as_str);
    match generated::call_api(spec.id, base_url, &arguments) {
        Ok(value) => {
            println!("{value}");
            ExitCode::SUCCESS
        }
        Err(error) => {
            let body = json!({
                "error": {
                    "kind": error.kind.as_str(),
                    "function": error.function,
                    "message": error.message,
                }
            });
            println!("{body}");
            ExitCode::from(FAILED)
        }
    }
}

fn run_mcp(sub: &ArgMatches) -> ExitCode {
    let allow_network = sub.get_flag("allow-network");
    let runtime = match tokio::runtime::Runtime::new() {
        Ok(runtime) => runtime,
        Err(error) => {
            eprintln!("brasili mcp: cannot start the runtime: {error}");
            return ExitCode::from(FAILED);
        }
    };
    match runtime.block_on(mcp::serve(allow_network)) {
        Ok(()) => ExitCode::SUCCESS,
        Err(error) => {
            eprintln!("brasili mcp: {error}");
            ExitCode::from(FAILED)
        }
    }
}

fn exit_code(failed: bool) -> ExitCode {
    ExitCode::from(if failed { FAILED } else { 0 })
}
