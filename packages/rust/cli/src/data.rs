//! `brasili data`: the bundled data tables, listed and exported with their provenance. The tables
//! and their provenance come from spec/data, through `generated_tables.rs`.
//!
//! CSV: a header line, then one line per row, on stdout. The provenance goes to stderr, as lines
//! that start with `#`, with the notice of the table after them. A list cell is one field, its
//! entries joined with `;`. A missing value is an empty field, written `""` when it is the only
//! field. JSON: one object with `table`, `provenance` (`dataVersion`, `licence`, `sources`,
//! `notice`), `columns` and `rows`, where each row is an object keyed by column name, a missing
//! value is `null`, and a list is an array.

use crate::csv;
use crate::generated_tables::DATA_TABLES;
use crate::output;

use clap::builder::PossibleValuesParser;
use clap::{Arg, ArgMatches, Command};
use serde_json::{Map, Value, json};
use std::process::ExitCode;

const USAGE: u8 = 2;

/// One cell of a table: a text, a missing value, or the entries of a list.
#[derive(Clone, Copy)]
pub enum Cell {
    Text(&'static str),
    Missing,
    List(&'static [&'static str]),
}

impl From<&'static str> for Cell {
    fn from(text: &'static str) -> Self {
        Self::Text(text)
    }
}

impl From<Option<&'static str>> for Cell {
    fn from(text: Option<&'static str>) -> Self {
        text.map_or(Self::Missing, Self::Text)
    }
}

impl From<&'static [&'static str]> for Cell {
    fn from(entries: &'static [&'static str]) -> Self {
        Self::List(entries)
    }
}

/// One bundled data table: its provenance, its columns, its notice, and a function that reads its
/// rows.
pub struct DataTable {
    pub name: &'static str,
    pub data_version: &'static str,
    pub licence: &'static str,
    /// Each source as (id, locator).
    pub sources: &'static [(&'static str, &'static str)],
    pub notice: Option<&'static str>,
    pub columns: &'static [&'static str],
    pub rows: fn() -> Vec<Vec<Cell>>,
}

/// The `data` command: `list`, and `export <table> --format csv|json`.
#[must_use]
pub fn command() -> Command {
    Command::new("data")
        .about("The bundled data tables, with their provenance")
        .subcommand_required(true)
        .subcommand(Command::new("list").about("Print the name of each table"))
        .subcommand(
            Command::new("export")
                .about("Print one table with its provenance: CSV, or one JSON object")
                .arg(
                    Arg::new("table")
                        .required(true)
                        .help("The table name, as `data list` prints it"),
                )
                .arg(
                    Arg::new("format")
                        .long("format")
                        .required(true)
                        .value_parser(PossibleValuesParser::new(["csv", "json"])),
                ),
        )
}

/// Runs `data list` or `data export`. A table name that is not one of the tables exits 2.
#[must_use]
pub fn run(matches: &ArgMatches) -> ExitCode {
    let usage = ExitCode::from(USAGE);
    matches.subcommand().map_or(usage, |(name, sub)| {
        if name == "list" {
            for table in DATA_TABLES {
                if let Some(code) = output::line(table.name) {
                    return code;
                }
            }
            ExitCode::SUCCESS
        } else {
            export(sub)
        }
    })
}

fn export(matches: &ArgMatches) -> ExitCode {
    let name = matches
        .get_one::<String>("table")
        .map_or("", String::as_str);
    let Some(table) = DATA_TABLES.iter().find(|t| t.name == name) else {
        let names: Vec<&str> = DATA_TABLES.iter().map(|t| t.name).collect();
        let message = format!(
            "brasili: no data table named `{name}`. The tables are: {}",
            names.join(", ")
        );
        eprintln!("{}", output::escape(&message));
        return ExitCode::from(USAGE);
    };
    let rows = (table.rows)();
    let json = matches.get_one::<String>("format").map(String::as_str) == Some("json");
    let text = if json {
        format!("{}\n", json_object(table, &rows))
    } else {
        csv_text(table, &rows)
    };
    if let Some(code) = output::write(&text) {
        return code;
    }
    if !json {
        eprint!("{}", provenance_text(table));
    }
    ExitCode::SUCCESS
}

/// The table as one JSON object: its provenance, its columns, and its rows keyed by column name.
fn json_object(table: &DataTable, rows: &[Vec<Cell>]) -> Value {
    let sources: Vec<Value> = table
        .sources
        .iter()
        .map(|(id, locator)| json!({ "id": id, "locator": locator }))
        .collect();
    let rows: Vec<Value> = rows
        .iter()
        .map(|row| {
            let keyed: Map<String, Value> = table
                .columns
                .iter()
                .zip(row)
                .map(|(column, cell)| ((*column).to_owned(), json_cell(*cell)))
                .collect();
            Value::Object(keyed)
        })
        .collect();
    json!({
        "table": table.name,
        "provenance": {
            "dataVersion": table.data_version,
            "licence": table.licence,
            "sources": sources,
            "notice": table.notice,
        },
        "columns": table.columns,
        "rows": rows,
    })
}

fn json_cell(cell: Cell) -> Value {
    match cell {
        Cell::Text(text) => Value::from(text),
        Cell::Missing => Value::Null,
        Cell::List(entries) => Value::from(entries),
    }
}

/// The table as CSV: a header line, then one record per row.
fn csv_text(table: &DataTable, rows: &[Vec<Cell>]) -> String {
    let mut out = csv::record(table.columns);
    for row in rows {
        let fields: Vec<String> = row.iter().map(|cell| csv_cell(*cell)).collect();
        let refs: Vec<&str> = fields.iter().map(String::as_str).collect();
        out += &csv::record(&refs);
    }
    out
}

fn csv_cell(cell: Cell) -> String {
    match cell {
        Cell::Text(text) => text.to_owned(),
        Cell::Missing => String::new(),
        Cell::List(entries) => entries.join(";"),
    }
}

/// The provenance of a table as lines that start with `#`, then its notice as it is, for stderr.
fn provenance_text(table: &DataTable) -> String {
    let mut lines = vec![
        format!("# table: {}", table.name),
        format!("# dataVersion: {}", table.data_version),
        format!("# licence: {}", table.licence),
    ];
    lines.extend(
        table
            .sources
            .iter()
            .map(|(id, locator)| format!("# source: {id}: {locator}")),
    );
    let mut out = lines.join("\n") + "\n";
    if let Some(notice) = table.notice {
        out += "\n";
        out += notice;
    }
    out
}

/// The notices of the bundled tables that have one, in table order, one after the other: what
/// `brasili notice` prints (DEC-203).
#[must_use]
pub fn notices() -> String {
    DATA_TABLES
        .iter()
        .filter_map(|table| table.notice)
        .collect::<Vec<_>>()
        .join("\n")
}
