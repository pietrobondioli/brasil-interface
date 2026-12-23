//! Output into a pipe whose reader has gone, as `brasili ... | head` leaves it: the command stops
//! quietly with exit 0. A write error that is not a closed pipe exits 1. Run as the real binary.

use std::error::Error;
use std::io::Write;
use std::process::{Command, Output, Stdio};

type TestResult = Result<(), Box<dyn Error>>;

fn bin() -> Command {
    Command::new(env!("CARGO_BIN_EXE_brasili"))
}

/// Runs brasili with `args` and `stdin`, its stdout a pipe that has no reader.
fn into_closed_pipe(args: &[&str], stdin: &[u8]) -> Result<Output, Box<dyn Error>> {
    let (reader, writer) = std::io::pipe()?;
    drop(reader);
    let mut child = bin()
        .args(args)
        .stdin(Stdio::piped())
        .stdout(writer)
        .stderr(Stdio::piped())
        .spawn()?;
    // The command may stop before it has read all of its stdin, so a failed write is not an error.
    if let Some(mut input) = child.stdin.take() {
        let _ = input.write_all(stdin);
    }
    Ok(child.wait_with_output()?)
}

fn assert_quiet(out: &Output) {
    assert!(out.status.success());
    assert_eq!(out.stderr, Vec::<u8>::new());
}

#[test]
fn a_closed_pipe_ends_data_list_quietly() -> TestResult {
    assert_quiet(&into_closed_pipe(&["data", "list"], b"")?);
    Ok(())
}

#[test]
fn a_closed_pipe_ends_data_export_quietly() -> TestResult {
    let args = ["data", "export", "cnae", "--format", "csv"];
    assert_quiet(&into_closed_pipe(&args, b"")?);
    Ok(())
}

#[test]
fn a_closed_pipe_ends_a_batch_quietly() -> TestResult {
    let out = into_closed_pipe(&["cpf", "is-valid", "-"], b"529.982.247-25\n")?;
    assert_quiet(&out);
    Ok(())
}

#[test]
fn a_failed_line_before_a_closed_pipe_still_exits_1() -> TestResult {
    let out = into_closed_pipe(&["cpf", "parse", "-"], b"12\n")?;
    assert_eq!(out.status.code(), Some(1));
    assert_eq!(out.stderr, Vec::<u8>::new());
    Ok(())
}

#[test]
fn a_closed_pipe_ends_a_single_result_quietly() -> TestResult {
    assert_quiet(&into_closed_pipe(
        &["cpf", "is-valid", "529.982.247-25"],
        b"",
    )?);
    Ok(())
}

#[test]
fn a_closed_pipe_ends_explain_quietly() -> TestResult {
    let calls: [&[&str]; 4] = [
        &["explain", "cpf", "529.982.247-25"],
        &["explain", "cpf", "529.982.247-25", "--json"],
        &["explain", "cpf", "529.982.247-26"],
        &["explain", "cpf", "12", "--json"],
    ];
    for args in calls {
        assert_quiet(&into_closed_pipe(args, b"")?);
    }
    Ok(())
}

#[cfg(unix)]
#[test]
fn a_write_error_that_is_not_a_closed_pipe_exits_1() -> TestResult {
    let full = std::fs::OpenOptions::new().write(true).open("/dev/full")?;
    let out = bin()
        .args(["data", "export", "cbo", "--format", "csv"])
        .stdout(full)
        .output()?;
    assert_eq!(out.status.code(), Some(1));
    assert!(String::from_utf8(out.stderr)?.contains("cannot write output"));
    Ok(())
}
