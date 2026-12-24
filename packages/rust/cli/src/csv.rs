//! A small RFC 4180 reader and writer. The reader takes any one-character separator, since
//! spreadsheets in Brazil write `;`. It reads quoted fields with doubled quotes, separators and
//! line breaks inside quotes, CRLF, LF and a lone CR as record ends, and a leading UTF-8 byte order
//! mark. A blank line is a record with no fields, and the line break that ends the text adds none.
//! The writer writes comma-separated records with LF line ends, and a lone empty field as `""`,
//! so that it is not read as a blank line.

use std::iter::Peekable;
use std::str::Chars;

/// How a field ended: at a separator, at a line break, or at the end of the text.
#[derive(Clone, Copy, PartialEq, Eq)]
enum End {
    Separator,
    LineBreak,
    Eof,
}

/// Reads CSV text into records of fields. A blank line is a record with no fields. A broken quote
/// is an error that names its record.
pub fn parse(text: &str, separator: char) -> Result<Vec<Vec<String>>, String> {
    let mut chars = text
        .strip_prefix('\u{feff}')
        .unwrap_or(text)
        .chars()
        .peekable();
    let mut records = Vec::new();
    while chars.peek().is_some() {
        let record_number = records.len() + 1;
        let blank = matches!(chars.peek(), Some('\r' | '\n'));
        let mut record = Vec::new();
        loop {
            let (value, end) = field(&mut chars, separator, record_number)?;
            if !blank {
                record.push(value);
            }
            if end != End::Separator {
                records.push(record);
                break;
            }
        }
    }
    Ok(records)
}

/// Reads one field: its value and how it ended.
fn field(
    chars: &mut Peekable<Chars<'_>>,
    separator: char,
    record: usize,
) -> Result<(String, End), String> {
    let mut value = String::new();
    if chars.peek() == Some(&'"') {
        chars.next();
        loop {
            match chars.next() {
                None => return Err(format!("record {record}: a quoted field is not closed")),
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
            Some(_) => return Err(format!("record {record}: text after a closing quote")),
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
    Ok((value, end))
}

/// The values of one column of CSV bytes, whose first record is the header.
///
/// A blank record is a row of empty values. A missing column, a record with another number of
/// fields than the header, and bytes that are not UTF-8 are errors, with the message to show.
pub fn column(bytes: &[u8], name: &str, separator: char) -> Result<Vec<String>, String> {
    let text = std::str::from_utf8(bytes).map_err(|_| "stdin is not UTF-8".to_owned())?;
    let mut records = parse(text, separator)?;
    if records.is_empty() {
        return Err("stdin has no header line".to_owned());
    }
    let header = records.remove(0);
    if header.is_empty() {
        return Err("the header line is blank".to_owned());
    }
    if header.iter().filter(|h| *h == name).count() > 1 {
        return Err(format!("the header has `{name}` more than once"));
    }
    let Some(index) = header.iter().position(|h| h == name) else {
        return Err(format!(
            "no column `{name}` in the header ({})",
            header.join(", ")
        ));
    };
    for (i, record) in records.iter().enumerate() {
        if !record.is_empty() && record.len() != header.len() {
            return Err(format!(
                "record {} does not match the header: {} against {} columns",
                i + 2,
                record.len(),
                header.len()
            ));
        }
    }
    // A blank record has no fields: its value in every column is empty.
    Ok(records
        .into_iter()
        .map(|mut record| {
            record
                .get_mut(index)
                .map(std::mem::take)
                .unwrap_or_default()
        })
        .collect())
}

/// One record of comma-separated fields, with its LF line end. A field with a comma, a quote or
/// a line break is quoted, and its quotes are doubled. A lone empty field is written as `""`.
#[must_use]
pub fn record(fields: &[&str]) -> String {
    if matches!(fields, [""]) {
        return "\"\"\n".to_owned();
    }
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
