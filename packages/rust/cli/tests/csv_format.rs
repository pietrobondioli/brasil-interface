//! The CSV reader and writer, as the library exposes them: RFC 4180 quoting, the separator of
//! choice, line ends, the byte order mark, blank lines, and the errors a broken file gives.

use brasili::csv::{column, parse, record};

fn rows(text: &str) -> Result<Vec<Vec<String>>, String> {
    parse(text, ',')
}

fn fields(line: &[&str]) -> Vec<String> {
    line.iter().map(|s| (*s).to_owned()).collect()
}

#[test]
fn reads_plain_records_with_lf_and_crlf() {
    assert_eq!(
        rows("a,b\n1,2\n"),
        Ok(vec![fields(&["a", "b"]), fields(&["1", "2"])])
    );
    assert_eq!(
        rows("a,b\r\n1,2\r\n"),
        Ok(vec![fields(&["a", "b"]), fields(&["1", "2"])])
    );
}

#[test]
fn a_last_record_needs_no_line_end() {
    assert_eq!(
        rows("a,b\n1,2"),
        Ok(vec![fields(&["a", "b"]), fields(&["1", "2"])])
    );
}

#[test]
fn empty_fields_are_kept() {
    assert_eq!(rows(",x,\n"), Ok(vec![fields(&["", "x", ""])]));
    assert_eq!(rows("\"\"\n"), Ok(vec![fields(&[""])]));
}

#[test]
fn no_text_is_no_record() {
    assert_eq!(rows(""), Ok(Vec::<Vec<String>>::new()));
}

#[test]
fn a_blank_line_is_a_record_with_no_fields() {
    // The line break that ends the text adds no record; every other blank line does.
    assert_eq!(rows("\n"), Ok(vec![Vec::<String>::new()]));
    assert_eq!(rows("\r\n"), Ok(vec![Vec::<String>::new()]));
    assert_eq!(
        rows("a\n\nb\r\n\r\n"),
        Ok(vec![fields(&["a"]), Vec::new(), fields(&["b"]), Vec::new()])
    );
}

#[test]
fn a_lone_carriage_return_ends_a_record() {
    assert_eq!(rows("a\rb"), Ok(vec![fields(&["a"]), fields(&["b"])]));
}

#[test]
fn a_leading_byte_order_mark_is_no_part_of_the_first_field() {
    assert_eq!(
        rows("\u{feff}nome,cpf\n"),
        Ok(vec![fields(&["nome", "cpf"])])
    );
}

#[test]
fn quoted_fields_keep_commas_quotes_and_line_breaks() {
    let text = "\"a, b\",\"say \"\"hi\"\"\",\"line\none\"\r\n";
    assert_eq!(
        rows(text),
        Ok(vec![fields(&["a, b", "say \"hi\"", "line\none"])])
    );
    let crlf = "\"x\r\ny\"\n";
    assert_eq!(rows(crlf), Ok(vec![fields(&["x\r\ny"])]));
}

#[test]
fn quotes_inside_an_unquoted_field_are_kept() {
    assert_eq!(rows("5\"x,y\n"), Ok(vec![fields(&["5\"x", "y"])]));
}

#[test]
fn the_separator_can_be_any_one_character() {
    assert_eq!(
        parse("nome;cpf\r\n\"Ana; B\";1\r\n", ';').unwrap(),
        vec![fields(&["nome", "cpf"]), fields(&["Ana; B", "1"])]
    );
}

#[test]
fn an_unclosed_quote_is_an_error_with_its_record() {
    assert_eq!(
        parse("a\n\"b\n", ',').unwrap_err(),
        "record 2: a quoted field is not closed"
    );
}

#[test]
fn text_after_a_closing_quote_is_an_error() {
    assert_eq!(
        parse("\"a\"b,c\n", ',').unwrap_err(),
        "record 1: text after a closing quote"
    );
}

#[test]
fn a_column_is_read_by_its_header_name() {
    let text = "nome,cpf,uf\nAna,1,SP\n\"Bia, B\",2,RJ\n";
    assert_eq!(column(text.as_bytes(), "cpf", ',').unwrap(), vec!["1", "2"]);
    assert_eq!(
        column(text.as_bytes(), "nome", ',').unwrap(),
        vec!["Ana", "Bia, B"]
    );
}

#[test]
fn a_column_read_refuses_bytes_that_are_not_utf8() {
    assert_eq!(
        column(&[0x63, 0xff], "c", ',').unwrap_err(),
        "stdin is not UTF-8"
    );
}

#[test]
fn a_column_read_refuses_input_with_no_header_line() {
    assert_eq!(
        column(b"", "cpf", ',').unwrap_err(),
        "stdin has no header line"
    );
}

#[test]
fn a_column_read_refuses_a_blank_header_line() {
    assert_eq!(
        column(b"\ncpf\n", "cpf", ',').unwrap_err(),
        "the header line is blank"
    );
}

#[test]
fn a_column_read_names_the_columns_it_has_when_one_is_missing() {
    assert_eq!(
        column(b"a,b\n1,2\n", "cpf", ',').unwrap_err(),
        "no column `cpf` in the header (a, b)"
    );
}

#[test]
fn a_column_read_refuses_a_record_of_another_width() {
    assert_eq!(
        column(b"a,b\n1,2\n3\n", "a", ',').unwrap_err(),
        "record 3 does not match the header: 1 against 2 columns"
    );
}

#[test]
fn a_column_read_takes_a_blank_record_as_a_row_of_empty_values() {
    assert_eq!(
        column(b"cpf\n\n123\n", "cpf", ',').unwrap(),
        vec!["", "123"]
    );
    assert_eq!(
        column(b"nome,cpf\nAna,1\n\n", "cpf", ',').unwrap(),
        vec!["1", ""]
    );
}

#[test]
fn a_record_is_written_with_commas_and_one_line_end() {
    assert_eq!(record(&["a", "", "c"]), "a,,c\n");
}

#[test]
fn a_lone_empty_field_is_written_quoted_so_it_is_not_a_blank_line() {
    assert_eq!(record(&[""]), "\"\"\n");
    assert_eq!(rows(&record(&[""])), Ok(vec![fields(&[""])]));
}

#[test]
fn a_record_quotes_a_field_with_a_comma_a_quote_or_a_line_break() {
    assert_eq!(
        record(&["a,b", "say \"hi\"", "x\ny", "x\ry"]),
        "\"a,b\",\"say \"\"hi\"\"\",\"x\ny\",\"x\ry\"\n"
    );
}

#[test]
fn what_the_writer_writes_the_reader_reads_back() {
    let fields = ["a,b", "say \"hi\"", "", "line\none"];
    let line = record(&fields);
    assert_eq!(
        rows(&line),
        Ok(vec![
            fields
                .iter()
                .map(|s| (*s).to_owned())
                .collect::<Vec<String>>()
        ])
    );
}
