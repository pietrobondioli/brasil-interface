//! The eval binary on its stdin and stdout, as the conformance runner drives it.

use std::error::Error;
use std::io::Write;
use std::process::{Command, Stdio};

#[test]
fn one_request_line_gives_one_reply_line() -> Result<(), Box<dyn Error>> {
    let mut child = Command::new(env!("CARGO_BIN_EXE_eval"))
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .spawn()?;
    let mut stdin = child.stdin.take().ok_or("stdin")?;
    stdin.write_all(b"{\"fn\":\"cpf.isValid\",\"args\":[\"172.868.097-25\"]}\n")?;
    drop(stdin);
    let output = child.wait_with_output()?;
    assert_eq!(
        String::from_utf8_lossy(&output.stdout),
        "{\"returns\":true}\n"
    );
    assert!(output.status.success());
    Ok(())
}
