//! Writes a command's output to stdout. A reader that stops early, as `brasili ... | head` does, is
//! not an error: the command stops writing and exits 0 with nothing on stderr. Any other write
//! error (a full disk, say) is reported and exits 1.

use std::io::{self, Write};
use std::process::ExitCode;

const FAILED: u8 = 1;

/// Writes `text` as it is. `None` when it was written; otherwise the exit code the command returns
/// now, without writing anything more.
#[must_use]
pub fn write(text: &str) -> Option<ExitCode> {
    match send(text) {
        Ok(()) => None,
        Err(error) if error.kind() == io::ErrorKind::BrokenPipe => Some(ExitCode::SUCCESS),
        Err(error) => {
            eprintln!("brasili: cannot write output: {error}");
            Some(ExitCode::from(FAILED))
        }
    }
}

/// Writes `text` and a newline. See [`write`].
#[must_use]
pub fn line(text: &str) -> Option<ExitCode> {
    write(&format!("{text}\n"))
}

fn send(text: &str) -> io::Result<()> {
    let mut out = io::stdout().lock();
    out.write_all(text.as_bytes())?;
    out.flush()
}
