//! `-` as the first argument: the plain form reads one value per line, and `--column` reads a CSV
//! with a header line from stdin and uses one of its columns. Run as the real binary.

use std::error::Error;
use std::io::Write;
use std::process::{Command, Output, Stdio};

type TestResult = Result<(), Box<dyn Error>>;

const CPF: &str = "172.868.097-25";

fn bin() -> Command {
    Command::new(env!("CARGO_BIN_EXE_brasili"))
}

/// Runs `brasili cpf is-valid` with the given arguments and stdin.
fn batch(args: &[&str], stdin: &[u8]) -> std::io::Result<Output> {
    let mut child = bin()
        .args(["cpf", "is-valid"])
        .args(args)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()?;
    child
        .stdin
        .take()
        .ok_or_else(|| std::io::Error::other("no stdin"))?
        .write_all(stdin)?;
    child.wait_with_output()
}

#[test]
fn plain_dash_reads_one_value_per_line() -> TestResult {
    let out = batch(&["-"], format!("{CPF}\n123\n").as_bytes())?;
    assert_eq!(String::from_utf8(out.stdout)?, "true\nfalse\n");
    assert!(out.status.success());
    Ok(())
}

#[test]
fn column_reads_the_named_column_one_result_per_row() -> TestResult {
    let csv = format!("nome,cpf\nAna,{CPF}\nBia,123\n");
    let out = batch(&["-", "--column", "cpf"], csv.as_bytes())?;
    assert_eq!(String::from_utf8(out.stdout)?, "true\nfalse\n");
    assert!(out.status.success());
    Ok(())
}

#[test]
fn a_blank_line_is_a_row_with_an_empty_value() -> TestResult {
    let out = batch(&["-", "--column", "cpf"], b"cpf\n\n")?;
    assert_eq!(String::from_utf8(out.stdout)?, "false\n");
    let csv = format!("nome,cpf\nAna,{CPF}\n\n");
    let out = batch(&["-", "--column", "cpf"], csv.as_bytes())?;
    assert_eq!(String::from_utf8(out.stdout)?, "true\nfalse\n");
    assert!(out.status.success());
    Ok(())
}

#[test]
fn column_takes_quoted_fields_doubled_quotes_commas_and_line_breaks() -> TestResult {
    let csv = format!("\"nome\",\"cpf\"\r\n\"Ana, \"\"A\"\"\nB\",\"{CPF}\"\r\n\"Bia\",123\r\n");
    let out = batch(&["-", "--column", "cpf"], csv.as_bytes())?;
    assert_eq!(String::from_utf8(out.stdout)?, "true\nfalse\n");
    Ok(())
}

#[test]
fn column_takes_a_utf8_byte_order_mark_and_crlf() -> TestResult {
    let csv = format!("\u{feff}cpf\r\n{CPF}\r\n");
    let out = batch(&["-", "--column", "cpf"], csv.as_bytes())?;
    assert_eq!(String::from_utf8(out.stdout)?, "true\n");
    Ok(())
}

#[test]
fn separator_chooses_the_separator_of_the_csv() -> TestResult {
    let csv = format!("nome;cpf\r\n\"Ana; A\";{CPF}\r\n");
    let out = batch(
        &["-", "--column", "cpf", "--separator", ";"],
        csv.as_bytes(),
    )?;
    assert_eq!(String::from_utf8(out.stdout)?, "true\n");
    Ok(())
}

#[test]
fn json_output_works_with_a_column() -> TestResult {
    let csv = format!("cpf\n{CPF}\n");
    let out = batch(&["-", "--column", "cpf", "--json"], csv.as_bytes())?;
    assert_eq!(String::from_utf8(out.stdout)?, "{\"returns\":true}\n");
    Ok(())
}

#[test]
fn a_missing_column_exits_2_and_prints_nothing() -> TestResult {
    let out = batch(&["-", "--column", "zzz"], b"cpf\n123\n")?;
    assert_eq!(out.status.code(), Some(2));
    assert_eq!(out.stdout, Vec::<u8>::new());
    assert!(String::from_utf8(out.stderr)?.contains("no column `zzz` in the header (cpf)"));
    Ok(())
}

#[test]
fn a_broken_file_exits_2_and_prints_nothing() -> TestResult {
    let cases: [&[u8]; 4] = [b"cpf\n\"123\n", b"cpf,x\n123\n", b"", b"cpf\n\xff\n"];
    for csv in cases {
        let out = batch(&["-", "--column", "cpf"], csv)?;
        assert_eq!(
            out.status.code(),
            Some(2),
            "{}",
            String::from_utf8_lossy(csv)
        );
        assert_eq!(out.stdout, Vec::<u8>::new());
        assert_ne!(out.stderr, Vec::<u8>::new());
    }
    Ok(())
}

#[test]
fn a_column_named_twice_in_the_header_exits_2_and_prints_nothing() -> TestResult {
    let csv = format!("cpf,x,cpf\n{CPF},1,{CPF}\n");
    let out = batch(&["-", "--column", "cpf"], csv.as_bytes())?;
    assert_eq!(out.status.code(), Some(2));
    assert_eq!(out.stdout, Vec::<u8>::new());
    assert!(String::from_utf8(out.stderr)?.contains("the header has `cpf` more than once"));
    Ok(())
}

#[test]
fn control_characters_in_a_header_are_escaped_in_the_error() -> TestResult {
    let out = batch(&["-", "--column", "zzz"], b"\x1b]0;t\x07cpf\n123\n")?;
    assert_eq!(out.status.code(), Some(2));
    let stderr = String::from_utf8(out.stderr)?;
    assert!(
        !stderr.contains('\u{1b}') && !stderr.contains('\u{7}'),
        "{stderr}"
    );
    assert!(stderr.contains("\\u{1b}]0;t\\u{7}cpf"), "{stderr}");
    Ok(())
}

/// `pix-code build` over the records of a CSV column.
fn build_rows(csv: &str) -> std::io::Result<Output> {
    let mut child = bin()
        .args(["pix-code", "build", "-", "--column", "payload"])
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()?;
    child
        .stdin
        .take()
        .ok_or_else(|| std::io::Error::other("no stdin"))?
        .write_all(csv.as_bytes())?;
    child.wait_with_output()
}

#[test]
fn a_key_with_a_line_break_or_control_characters_keeps_one_line_per_row() -> TestResult {
    // The JSON escapes are written out in the CSV, so the keys themselves hold the characters.
    let csv = "payload\n{\"a\\nb\":1}\n{\"\\u001b]0;t\\u0007\":1}\n{}\n";
    let out = build_rows(csv)?;
    let stdout = String::from_utf8(out.stdout)?;
    assert_eq!(stdout.lines().count(), 3, "{stdout}");
    assert!(stdout.contains("unknown field a\\u{a}b"), "{stdout}");
    assert!(!stdout.contains('\u{1b}'), "{stdout}");
    assert_eq!(out.status.code(), Some(1));
    Ok(())
}

#[test]
fn column_without_a_dash_exits_2() -> TestResult {
    let out = bin()
        .args(["cpf", "is-valid", CPF, "--column", "cpf"])
        .output()?;
    assert_eq!(out.status.code(), Some(2));
    assert!(String::from_utf8(out.stderr)?.contains("--column needs - as the first argument"));
    Ok(())
}

#[test]
fn separator_needs_a_column_and_one_character() -> TestResult {
    let out = bin()
        .args(["cpf", "is-valid", "-", "--separator", ";"])
        .output()?;
    assert_eq!(out.status.code(), Some(2));
    for bad in ["ab", "", "\""] {
        let out = batch(&["-", "--column", "cpf", "--separator", bad], b"cpf\n")?;
        assert_eq!(out.status.code(), Some(2), "separator {bad:?}");
    }
    Ok(())
}

#[cfg(unix)]
#[test]
fn a_stdin_that_cannot_be_read_exits_1_in_both_forms() -> TestResult {
    use std::fs::File;

    for args in [&["-"][..], &["-", "--column", "cpf"][..]] {
        let dir = File::open(std::env::temp_dir())?;
        let out = bin()
            .args(["cpf", "is-valid"])
            .args(args)
            .stdin(Stdio::from(dir))
            .output()?;
        assert_eq!(out.status.code(), Some(1), "{args:?}");
        assert!(String::from_utf8(out.stderr)?.contains("cannot read stdin"));
    }
    Ok(())
}
