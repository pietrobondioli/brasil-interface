"""Tests for the Dart record tables: a one-column record keeps the comma that makes it a record."""

from tools.codegen import model
from tools.codegen.langs import dart
from tools.codegen.test_lang_dart import make_domain


def test_table_lines_keep_the_comma_of_a_one_column_record() -> None:
    table = model.RowTable("demo.R1", ["ddd"], [["11"]], large=False)
    text = dart.table_lines(make_domain([]), "codes", table)
    assert "const List<(String,)> demoCodes = [" in text
    assert "  ('11',)," in text
