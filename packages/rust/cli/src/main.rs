//! `brasili`: the brasil-interface command line and its MCP server. The commands are built from
//! the table in `generated.rs`, so the names and help text come from the spec.

use brasili::{call, csv, data, explain, generated, mcp, output};

use std::error::Error as StdError;
use std::io::{self, BufRead, Read};
use std::process::ExitCode;

use call::{Failure, Request, value_of};
use clap::builder::PossibleValuesParser;
use clap::error::ContextValue;
use clap::{Arg, ArgAction, ArgMatches, Command};
use generated::{COMMANDS, CommandSpec, DOMAINS, Kind};
use serde_json::{Map, Value, json};

const USAGE: u8 = 2;
const FAILED: u8 = 1;

fn main() -> ExitCode {
    let matches = match cli().try_get_matches() {
        Ok(matches) => matches,
        Err(error) if error.use_stderr() => {
            eprint!("{}", escaped_error(error).render());
            return ExitCode::from(USAGE);
        }
        Err(error) => error.exit(),
    };
    let json = matches.get_flag("json");
    let usage = ExitCode::from(USAGE);
    matches
        .subcommand()
        .map_or(usage, |(name, sub)| match name {
            "mcp" => run_mcp(sub),
            "data" => data::run(sub),
            explain::OP => explain::run(sub, json),
            "notice" => output::write(&data::notices()).unwrap_or(ExitCode::SUCCESS),
            domain => run_command(domain, sub, json),
        })
}

/// Clap quotes what was typed in its message. The typed text is escaped in the error before clap
/// builds the message, so a line break or a control in it cannot start a line of its own on stderr.
fn escaped_error(mut error: clap::Error) -> clap::Error {
    let typed: Vec<_> = error
        .context()
        .filter_map(|(kind, value)| match value {
            ContextValue::String(text) => Some((kind, ContextValue::String(output::escape(text)))),
            ContextValue::StyledStrs(items) => Some((
                kind,
                ContextValue::StyledStrs(
                    items
                        .iter()
                        .map(|item| {
                            clap::builder::StyledStr::from(output::escape(&item.to_string()))
                        })
                        .collect(),
                ),
            )),
            _ => None,
        })
        .collect();
    for (kind, value) in typed {
        error.insert(kind, value);
    }
    error
}

fn cli() -> Command {
    let mut root = Command::new("brasili")
        .about("Brazilian documents, dates, amounts, Pix, boletos and public APIs, from one spec")
        .subcommand_required(true)
        .arg_required_else_help(true)
        .arg(
            Arg::new("json")
                .long("json")
                .global(true)
                .action(ArgAction::SetTrue)
                .help("Print the result as JSON"),
        );
    for domain in DOMAINS.iter().copied().flatten() {
        let mut group = Command::new(domain.cli_domain)
            .about(domain.summary)
            .subcommand_required(true);
        for command in COMMANDS
            .iter()
            .copied()
            .flatten()
            .filter(|c| c.cli_domain == domain.cli_domain)
        {
            group = group.subcommand(operation(command));
        }
        root = root.subcommand(group);
    }
    root = root.subcommand(explain::command());
    root = root.subcommand(
        Command::new("notice")
            .about("Print the notices of the bundled tables that have one (DEC-203)"),
    );
    root = root.subcommand(data::command());
    root.subcommand(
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
    for (i, (name, kind)) in command.params.iter().enumerate() {
        let what = if *kind == Kind::Record {
            "One JSON object"
        } else {
            "The value to use"
        };
        let arg = Arg::new(*name).required(true).allow_hyphen_values(true);
        cmd = cmd.arg(if i == 0 {
            arg.help(format!("{what}, or - to read one per line from stdin"))
        } else {
            arg
        });
    }
    for option in command.options {
        // A bool option and its --no- twin share a json name; each conflicts with the other.
        let twin = command
            .options
            .iter()
            .find(|o| o.json == option.json && o.cli != option.cli);
        let mut arg = Arg::new(option.cli).long(option.cli);
        if let Some(twin) = twin {
            arg = arg.conflicts_with(twin.cli);
        }
        cmd = cmd.arg(if matches!(option.kind, Kind::Flag | Kind::Unset) {
            arg.action(ArgAction::SetTrue)
        } else if option.choices.is_empty() {
            arg.allow_hyphen_values(true)
        } else {
            arg.value_parser(PossibleValuesParser::new(option.choices))
                .help(format!(
                    "One of the allowed values; default {}",
                    option.default
                ))
        });
    }
    cmd.arg(
        Arg::new("column")
            .long("column")
            .value_name("NAME")
            .help("With -, the column of the CSV on stdin (its first line is the header)"),
    )
    .arg(
        Arg::new("separator")
            .long("separator")
            .value_name("CHAR")
            .requires("column")
            .value_parser(separator)
            .help("The separator of the CSV, one character; default ,"),
    )
}

/// The value of `--separator`: one character that is not a quote or a line break.
fn separator(text: &str) -> Result<char, String> {
    let mut chars = text.chars();
    match (chars.next(), chars.next()) {
        (Some(c), None) if !matches!(c, '"' | '\r' | '\n') => Ok(c),
        _ => Err("the separator is one character, not a quote or a line break".to_owned()),
    }
}

/// Spec function from a command line: `<domain> <op> [arguments] [options]`.
fn run_command(domain: &str, sub: &ArgMatches, json: bool) -> ExitCode {
    let usage = ExitCode::from(USAGE);
    sub.subcommand().map_or(usage, |(op, args)| {
        let usage = ExitCode::from(USAGE);
        COMMANDS
            .iter()
            .copied()
            .flatten()
            .find(|c| c.cli_domain == domain && c.cli_op == op)
            .map_or(usage, |command| run_operation(command, args, json))
    })
}

fn run_operation(command: &CommandSpec, matches: &ArgMatches, json: bool) -> ExitCode {
    let mut options = Map::new();
    for option in command.options {
        let value = if option.kind == Kind::Flag {
            matches.get_flag(option.cli).then_some(Value::Bool(true))
        } else if option.kind == Kind::Unset {
            matches.get_flag(option.cli).then_some(Value::Bool(false))
        } else {
            let text = matches.get_one::<String>(option.cli);
            text.map(|text| value_of(option.kind, text))
        };
        options.extend(value.map(|value| (option.json.to_owned(), value)));
    }
    let args: Vec<Value> = command
        .params
        .iter()
        .filter_map(|(name, kind)| {
            matches
                .get_one::<String>(name)
                .map(|text| value_of(*kind, text))
        })
        .collect();
    let column = matches.get_one::<String>("column");
    if let ([(_, kind), ..], [first, rest @ ..]) = (command.params, args.as_slice())
        && first == "-"
    {
        let separator = matches.get_one::<char>("separator").copied();
        let separator = separator.unwrap_or(',');
        return column.map_or_else(
            || {
                batch(
                    command,
                    *kind,
                    io::stdin().lock().lines(),
                    rest,
                    &options,
                    json,
                )
            },
            |name| batch_column(command, *kind, name, separator, rest, &options, json),
        );
    }
    if column.is_some() {
        eprintln!("brasili: --column needs - as the first argument");
        return ExitCode::from(USAGE);
    }
    let outcome = invoke(command, &args, &options);
    let text = result_line(&outcome, json);
    if outcome.is_ok() || json {
        if let Some(code) = output::line(&text) {
            return code;
        }
    } else {
        eprintln!("{text}");
    }
    exit_code(outcome.is_err())
}

fn invoke(
    command: &CommandSpec,
    args: &[Value],
    options: &Map<String, Value>,
) -> Result<Value, Failure> {
    let id = command.id;
    call::run(&Request { id, args, options })
}

/// `-` as the first argument, which is of this kind: one result line per input line, exit 1 if any
/// line failed.
fn batch(
    command: &CommandSpec,
    kind: Kind,
    lines: impl Iterator<Item = io::Result<String>>,
    rest: &[Value],
    options: &Map<String, Value>,
    json: bool,
) -> ExitCode {
    let mut failed = false;
    for line in lines {
        let line = match line {
            Ok(line) => line,
            Err(error) => {
                eprintln!("brasili: cannot read stdin: {error}");
                return ExitCode::from(FAILED);
            }
        };
        let mut args = vec![value_of(kind, &line)];
        args.extend_from_slice(rest);
        let outcome = invoke(command, &args, options);
        failed |= outcome.is_err();
        if let Some(code) = output::line(&result_line(&outcome, json)) {
            return if failed { ExitCode::from(FAILED) } else { code };
        }
    }
    exit_code(failed)
}

/// `-` with `--column`: the values of that column of the CSV on stdin, one result line each. A
/// missing column or a broken file exits 2 before any line is printed.
fn batch_column(
    command: &CommandSpec,
    kind: Kind,
    name: &str,
    separator: char,
    rest: &[Value],
    options: &Map<String, Value>,
    json: bool,
) -> ExitCode {
    let mut bytes = Vec::new();
    let read = io::stdin().lock().read_to_end(&mut bytes);
    if let Err(error) = read {
        eprintln!("brasili: cannot read stdin: {error}");
        return ExitCode::from(FAILED);
    }
    match csv::column(&bytes, name, separator) {
        Ok(values) => batch(
            command,
            kind,
            values.into_iter().map(Ok),
            rest,
            options,
            json,
        ),
        Err(message) => {
            eprintln!("brasili: {}", output::escape(&message));
            ExitCode::from(USAGE)
        }
    }
}

/// The result of one call as text. Plain: the value, or `function: kind: message`, escaped, since
/// a key or a value of the input can be in either (`output::escape`); an object or an array is JSON
/// text, so it gets JSON's escapes (`output::escape_json`). JSON: `{"returns": ...}` or
/// `{"error": {"kind", "function", "message", "rule"}}`, which JSON escapes by its own rules.
fn result_line(outcome: &Result<Value, Failure>, json: bool) -> String {
    match (outcome, json) {
        (Ok(Value::String(text)), false) => output::escape(text),
        (Ok(value), false) => output::escape_json(&value.to_string()),
        (Ok(value), true) => json!({ "returns": value }).to_string(),
        (Err(failure), false) => {
            let (kind, function, message) = failure.parts();
            output::escape(&format!("{function}: {kind}: {message}"))
        }
        (Err(failure), true) => failure.to_json().to_string(),
    }
}

/// Serves MCP until the client closes stdin. A runtime or server failure exits 1.
fn run_mcp(sub: &ArgMatches) -> ExitCode {
    let allow_network = sub.get_flag("allow-network");
    let outcome = tokio::runtime::Runtime::new()
        .map_err(Box::<dyn StdError>::from)
        .and_then(|runtime| runtime.block_on(mcp::serve(allow_network)));
    match outcome {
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
