//! `brasili data list` and `brasili data export`, run as the real binary: every table in both
//! formats, the provenance on stderr and in the JSON object, and the usage errors.

use std::error::Error;
use std::process::{Command, Output};

use brasili::csv::parse;
use serde_json::Value;

type TestResult = Result<(), Box<dyn Error>>;

fn bin() -> Command {
    Command::new(env!("CARGO_BIN_EXE_brasili"))
}

fn run(args: &[&str]) -> std::io::Result<Output> {
    bin().args(args).output()
}

fn names() -> Result<Vec<String>, Box<dyn Error>> {
    let out = run(&["data", "list"])?;
    assert!(out.status.success());
    Ok(String::from_utf8(out.stdout)?
        .lines()
        .map(str::to_owned)
        .collect())
}

/// The JSON object a table exports as.
fn export_json(table: &str) -> Result<Value, Box<dyn Error>> {
    let out = run(&["data", "export", table, "--format", "json"])?;
    assert!(
        out.status.success(),
        "{table}: {}",
        String::from_utf8_lossy(&out.stderr)
    );
    Ok(serde_json::from_slice(&out.stdout)?)
}

#[test]
fn list_names_every_table_once_in_kebab_case() -> TestResult {
    let names = names()?;
    assert_eq!(names.len(), 18);
    assert!(names.contains(&"cbo".to_owned()));
    assert!(names.contains(&"cep-ranges".to_owned()));
    assert!(names.contains(&"pix-key-area-codes".to_owned()));
    let mut unique = names.clone();
    unique.dedup();
    assert_eq!(unique, names);
    Ok(())
}

#[test]
fn each_table_starts_with_the_value_its_spec_file_starts_with() -> TestResult {
    // The first value of the first row of each spec/data file.
    let first = [
        ("area-codes", "1100015"),
        ("banks", "00000000"),
        ("cbo", "010105"),
        ("cep-ranges", "01000000"),
        ("cest", "01.001.00"),
        ("cest-segments", "01"),
        ("cfop", "1.101"),
        ("cid10", "A000"),
        ("class-trib", "000001"),
        ("cnae", "0111301"),
        ("cst-ibs-cbs", "000"),
        ("legal-nature", "1015"),
        ("municipalities", "1100015"),
        ("nbs", "101011100"),
        ("ncm", "0101.21.00"),
        ("pix-key-area-codes", "11"),
        ("service-item", "1.01"),
        ("states", "11"),
    ];
    assert_eq!(names()?.len(), first.len());
    for (table, value) in first {
        let out = run(&["data", "export", table, "--format", "csv"])?;
        let records = parse(&String::from_utf8(out.stdout)?, ',')?;
        assert_eq!(records[1][0], value, "{table}");
    }
    Ok(())
}

#[test]
fn every_table_exports_the_same_rows_in_both_formats() -> TestResult {
    for table in names()? {
        let json = export_json(&table)?;
        let columns = json["columns"].as_array().ok_or("no columns")?.len();
        let rows = json["rows"].as_array().ok_or("no rows")?;
        assert!(!rows.is_empty(), "{table} has no rows");
        for row in rows {
            assert_eq!(
                row.as_object().ok_or("row is no object")?.len(),
                columns,
                "{table}"
            );
        }
        let out = run(&["data", "export", &table, "--format", "csv"])?;
        assert!(out.status.success());
        let records = parse(&String::from_utf8(out.stdout)?, ',')?;
        assert_eq!(
            records.len(),
            rows.len() + 1,
            "{table}: header plus one record per row"
        );
        assert_eq!(records[0].len(), columns, "{table}");
    }
    Ok(())
}

#[test]
fn the_json_object_has_the_provenance_and_the_rows() -> TestResult {
    let json = export_json("cbo")?;
    assert_eq!(json["table"], "cbo");
    assert_eq!(json["provenance"]["dataVersion"], "2023-06-22");
    assert!(
        json["provenance"]["licence"]
            .as_str()
            .is_some_and(|l| l.contains("CC BY-ND 3.0"))
    );
    assert_eq!(json["provenance"]["sources"][0]["id"], "mte-cbo-ocupacao");
    assert_eq!(json["columns"], serde_json::json!(["CODIGO", "TITULO"]));
    assert_eq!(json["rows"].as_array().map(Vec::len), Some(2694));
    assert_eq!(json["rows"][0]["CODIGO"], "010105");
    Ok(())
}

#[test]
fn the_cbo_notice_goes_with_the_table_in_json() -> TestResult {
    let json = export_json("cbo")?;
    let notice = json["provenance"]["notice"].as_str().ok_or("no notice")?;
    assert!(notice.contains("Creative Commons Atribuição-SemDerivações 3.0"));
    Ok(())
}

#[test]
fn the_cbo_csv_is_the_header_and_the_rows_with_the_notice_on_stderr() -> TestResult {
    let out = run(&["data", "export", "cbo", "--format", "csv"])?;
    assert!(out.status.success());
    let stdout = String::from_utf8(out.stdout)?;
    assert!(stdout.starts_with("CODIGO,TITULO\n010105,Oficial general da aeronáutica\n"));
    assert_eq!(stdout.lines().count(), 2695);
    let stderr = String::from_utf8(out.stderr)?;
    assert!(stderr.starts_with("# table: cbo\n# dataVersion: 2023-06-22\n"));
    assert!(stderr.contains("Creative Commons Atribuição-SemDerivações 3.0"));
    Ok(())
}

#[test]
fn a_list_cell_is_one_field_with_its_entries_joined_by_semicolons() -> TestResult {
    let out = run(&["data", "export", "cest", "--format", "csv"])?;
    let records = parse(&String::from_utf8(out.stdout)?, ',')?;
    let joined = records
        .iter()
        .find(|r| r[3].contains(';'))
        .ok_or("no list cell")?;
    assert!(joined[3].split(';').all(|entry| !entry.is_empty()));
    let json = export_json("cest")?;
    assert!(json["rows"][0]["NCM"].is_array());
    Ok(())
}

#[test]
fn a_missing_value_is_an_empty_field_in_csv_and_null_in_json() -> TestResult {
    let json = export_json("banks")?;
    let selic = json["rows"]
        .as_array()
        .and_then(|rows| rows.iter().find(|r| r["shortName"] == "Selic"))
        .ok_or("no Selic")?;
    assert!(selic["code"].is_null());
    let out = run(&["data", "export", "banks", "--format", "csv"])?;
    let records = parse(&String::from_utf8(out.stdout)?, ',')?;
    let row = records.iter().find(|r| r[1] == "Selic").ok_or("no Selic")?;
    assert_eq!(row[2], "");
    Ok(())
}

#[test]
fn a_table_the_core_does_not_hold_in_full_keeps_its_citation_column() -> TestResult {
    let json = export_json("cep-ranges")?;
    assert_eq!(
        json["columns"],
        serde_json::json!(["start", "end", "uf", "status", "note"])
    );
    let statuses = json["rows"].as_array().ok_or("no rows")?;
    assert!(statuses.iter().any(|r| r["status"] == "unsettled"));
    Ok(())
}

#[test]
fn an_unknown_table_exits_2_and_names_the_tables() -> TestResult {
    let out = run(&["data", "export", "nope", "--format", "csv"])?;
    assert_eq!(out.status.code(), Some(2));
    assert_eq!(out.stdout, Vec::<u8>::new());
    let stderr = String::from_utf8(out.stderr)?;
    assert!(stderr.contains("no data table named `nope`"));
    assert!(stderr.contains("area-codes, banks, cbo"));
    Ok(())
}

#[test]
fn an_unknown_table_name_is_escaped_on_stderr() -> TestResult {
    let out = run(&["data", "export", "\u{1b}[31mnope", "--format", "csv"])?;
    assert_eq!(out.status.code(), Some(2));
    let stderr = String::from_utf8(out.stderr)?;
    assert!(!stderr.contains('\u{1b}'), "{stderr}");
    assert!(
        stderr.contains("no data table named `\\u{1b}[31mnope`"),
        "{stderr}"
    );
    Ok(())
}

#[test]
fn the_banks_notice_goes_with_the_table_in_both_formats() -> TestResult {
    let json = export_json("banks")?;
    let notice = json["provenance"]["notice"].as_str().ok_or("no notice")?;
    assert!(notice.contains("ODbL 1.0"));
    let out = run(&["data", "export", "banks", "--format", "csv"])?;
    let stderr = String::from_utf8(out.stderr)?;
    assert!(stderr.contains("Open Database License 1.0"), "{stderr}");
    Ok(())
}

#[test]
fn export_needs_a_format_and_data_needs_a_subcommand() -> TestResult {
    assert_eq!(run(&["data", "export", "cbo"])?.status.code(), Some(2));
    assert_eq!(
        run(&["data", "export", "cbo", "--format", "xml"])?
            .status
            .code(),
        Some(2)
    );
    assert_eq!(run(&["data"])?.status.code(), Some(2));
    Ok(())
}
