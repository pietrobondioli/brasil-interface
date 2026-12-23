"""Tests for the Dart data tables (_dart_tables): the map and record layouts, and the cell splitter's refusal."""

import pytest

from tools.codegen import model
from tools.codegen.langs import _dart_tables
from tools.codegen.test_lang_dart import make_domain


def test_table_lines_write_a_key_table_as_a_string_map() -> None:
    table = model.KeyTable("demo.R1", {"1": "x"})
    text = _dart_tables.table_lines(make_domain([]), "codes", table)
    assert text == [
        "/// demo data `codes` (rule demo.R1).",
        "const Map<String, String> demoCodes = {",
        "  '1': 'x',",
        "};",
        "",
    ]


def test_table_lines_write_a_key_table_of_lists_as_a_list_map() -> None:
    table = model.KeyTable("demo.R1", {"1": ["DF", "GO"], "2": []})
    text = _dart_tables.table_lines(make_domain([]), "regions", table)
    assert "const Map<String, List<String>> demoRegions = {" in text


def test_table_lines_write_a_row_table_as_a_list_of_records() -> None:
    table = model.RowTable("demo.R1", ["code", "name"], [["1", "x"]], large=False)
    text = _dart_tables.table_lines(make_domain([]), "codes", table)
    assert "/// Columns: code, name." in text
    assert "const List<(String, String)> demoCodes = [" in text
    assert "  ('1', 'x')," in text


def test_table_lines_make_a_cell_nullable_when_a_row_has_none() -> None:
    rows: list[list[str | list[str] | None]] = [["1", None], ["2", "y"]]
    table = model.RowTable("demo.R1", ["code", "name"], rows, large=False)
    text = _dart_tables.table_lines(make_domain([]), "codes", table)
    assert "const List<(String, String?)> demoCodes = [" in text


def test_table_lines_wrap_a_long_row_one_cell_per_line() -> None:
    row: list[str | list[str] | None] = ["1" * 30, "2" * 30, "3" * 30]
    table = model.RowTable("demo.R1", ["a", "b", "c"], [row], large=False)
    text = _dart_tables.table_lines(make_domain([]), "codes", table)
    assert "  (" in text
    assert f"    '{row[0]}'," in text
    assert "  )," in text


def test_a_long_cell_with_no_space_is_refused_rather_than_split_mid_word() -> None:
    with pytest.raises(ValueError, match="no space to split at"):
        _dart_tables.cell_lines("x" * 200, {})
