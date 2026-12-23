//! A small RFC 4180 reader and writer. The reader takes any one-character separator, since
//! spreadsheets in Brazil write `;`. It reads quoted fields with doubled quotes, separators and
//! line breaks inside quotes, CRLF and LF record ends, and a leading UTF-8 byte order mark. A
//! blank line is no record. The writer writes comma-separated records with LF line ends.

use std::iter::Peekable;
use std::str::Chars;

/// How a field ended: at a separator, at a line break, or at the end of the text.
#[derive(Clone, Copy, PartialEq, Eq)]
enum End {
    Separator,
    LineBreak,
    Eof,
}

/// Reads CSV text into records of fields. A broken quote is an error that names its row.
pub fn parse(text: &str, separator: char) -> Result<Vec<Vec<String>>, String> {
    let mut chars = text
        .strip_prefix('\u{feff}')
        .unwrap_or(text)
        .chars()
        .peekable();
    let mut records = Vec::new();
    while chars.peek().is_some() {
        let row = records.len() + 1;
        let mut record = Vec::new();
        loop {
            let (value, quoted, end) = field(&mut chars, separator, row)?;
            if record.is_empty() && !quoted && value.is_empty() && end != End::Separator {
                break;
            }
            record.push(value);
            if end != End::Separator {
                records.push(record);
                break;
            }
        }
    }
    Ok(records)
}

/// Reads one field: its value, whether it was quoted, and how it ended.
fn field(
    chars: &mut Peekable<Chars<'_>>,
    separator: char,
    row: usize,
) -> Result<(String, bool, End), String> {
    let mut value = String::new();
    let quoted = chars.peek() == Some(&'"');
    if quoted {
        chars.next();
        loop {
            match chars.next() {
                None => return Err(format!("row {row}: a quoted field is not closed")),
                Some('"') if chars.peek() == Some(&'"') => {
                    chars.next();
                    value.push('"');
                }
                Some('"') => break,
                Some(c) => value.push(c),
            }
        }
        match chars.peek() {
            None | Some('\r' | '\n') => {}
            Some(&c) if c == separator => {}
            Some(_) => return Err(format!("row {row}: text after a closing quote")),
        }
    } else {
        while let Some(&c) = chars.peek() {
            if c == separator || c == '\r' || c == '\n' {
                break;
            }
            value.push(c);
            chars.next();
        }
    }
    let end = match chars.next() {
        None => End::Eof,
        Some('\r') if chars.peek() == Some(&'\n') => {
            chars.next();
            End::LineBreak
        }
        Some('\r' | '\n') => End::LineBreak,
        // The only character left that ends a field is the separator: the loops above stop at
        // nothing else.
        Some(_) => End::Separator,
    };
    Ok((value, quoted, end))
}

/// The values of one column of CSV bytes, whose first record is the header.
///
/// A missing column, a record with another number of fields than the header, and bytes that are
/// not UTF-8 are errors, with the message to show.
pub fn column(bytes: &[u8], name: &str, separator: char) -> Result<Vec<String>, String> {
    let text = std::str::from_utf8(bytes).map_err(|_| "stdin is not UTF-8".to_owned())?;
    let mut records = parse(text, separator)?;
    if records.is_empty() {
        return Err("stdin has no header line".to_owned());
    }
    let header = records.remove(0);
    let Some(index) = header.iter().position(|h| h == name) else {
        return Err(format!(
            "no column `{name}` in the header ({})",
            header.join(", ")
        ));
    };
    for (i, record) in records.iter().enumerate() {
        if record.len() != header.len() {
            return Err(format!(
                "row {} does not match the header: {} against {} columns",
                i + 2,
                record.len(),
                header.len()
            ));
        }
    }
    Ok(records
        .into_iter()
        .map(|mut record| record.swap_remove(index))
        .collect())
}

/// One record of comma-separated fields, with its LF line end. A field with a comma, a quote or
/// a line break is quoted, and its quotes are doubled.
#[must_use]
pub fn record(fields: &[&str]) -> String {
    let cells: Vec<String> = fields
        .iter()
        .map(|field| {
            if field.contains([',', '"', '\r', '\n']) {
                format!("\"{}\"", field.replace('"', "\"\""))
            } else {
                (*field).to_owned()
            }
        })
        .collect();
    let mut line = cells.join(",");
    line.push('\n');
    line
}
