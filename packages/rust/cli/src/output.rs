//! Writes a command's output to stdout. A reader that stops early, as `brasili ... | head` does, is
//! not an error: the command stops writing and exits 0 with nothing on stderr. Any other write
//! error (a full disk, say) is reported and exits 1.

use std::io::{self, Write};
use std::process::ExitCode;

const FAILED: u8 = 1;

/// Text from the input as a terminal may show it, with each character to escape written as `\u{..}`.
///
/// The characters to escape are the control characters (C0, DEL and C1), the bidirectional controls,
/// and the line and paragraph separators U+2028 and U+2029, which some tools split a line at. Every
/// other character stays. Only human-readable text goes through it: CSV and JSON on stdout are
/// written as they are.
#[must_use]
pub fn escape(text: &str) -> String {
    map_escaped(text, |c| format!("\\u{{{:x}}}", u32::from(c)))
}

/// The same characters as [`escape`], in the `\uXXXX` form of JSON, for JSON printed without `--json`.
#[must_use]
pub fn escape_json(text: &str) -> String {
    map_escaped(text, |c| format!("\\u{:04x}", u32::from(c)))
}

fn map_escaped(text: &str, form: impl Fn(char) -> String) -> String {
    let mut out = String::with_capacity(text.len());
    for c in text.chars() {
        if c.is_control() || is_bidi_control(c) || matches!(c, '\u{2028}' | '\u{2029}') {
            out += &form(c);
        } else {
            out.push(c);
        }
    }
    out
}

/// The bidirectional controls of Unicode (the `Bidi_Control` property).
const fn is_bidi_control(c: char) -> bool {
    matches!(
        c,
        '\u{61c}' | '\u{200e}' | '\u{200f}' | '\u{202a}'..='\u{202e}' | '\u{2066}'..='\u{2069}'
    )
}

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

#[cfg(test)]
mod tests {
    use super::{escape, escape_json};

    #[test]
    fn controls_and_bidirectional_controls_are_written_out_and_the_rest_stays() {
        let text = "ação\u{1b}[0m\n\u{7f}\u{9b}\u{202e}\u{2067}\u{2028}\u{2029}x";
        assert_eq!(
            escape(text),
            "ação\\u{1b}[0m\\u{a}\\u{7f}\\u{9b}\\u{202e}\\u{2067}\\u{2028}\\u{2029}x"
        );
    }

    #[test]
    fn json_text_gets_the_json_escapes() {
        assert_eq!(
            escape_json("{\"a\":\"\u{202e}\u{9b}\u{2028}\"}"),
            "{\"a\":\"\\u202e\\u009b\\u2028\"}"
        );
    }
}
