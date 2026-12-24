"""Tests for the Java data tables (langs/_java_tables.py): the exact text it writes."""

import pytest

from tools.codegen import model
from tools.codegen.langs import _java_tables as tables


def test_java_value_writes_a_string_or_a_list_of_strings() -> None:
    assert tables.java_value("SP") == '"SP"'
    assert tables.java_value(["SP", 'a"b']) == 'List.of("SP", "a\\"b")'


def test_key_table_is_a_map_of_strings_or_of_lists() -> None:
    assert tables.key_table("UF", model.KeyTable("demo.R1", {"01": "SP", "02": "RJ"})) == [
        "  // demo.R1",
        "  static final Map<String, String> UF =",
        "      Map.ofEntries(",
        '          Map.entry("01", "SP"),',
        '          Map.entry("02", "RJ"));',
        "",
    ]
    lists = tables.key_table("CODES", model.KeyTable("demo.R2", {"01": ["SP", "RJ"]}))
    assert lists[1] == "  static final Map<String, List<String>> CODES ="
    assert lists[3] == '          Map.entry("01", List.of("SP", "RJ")));'


def test_chunks_start_a_new_group_when_a_row_would_pass_the_limit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(tables, "CHUNK", 5)
    assert tables.chunks(["aaaa", "bbbb", "cc"]) == [["aaaa"], ["bbbb"], ["cc"]]
    assert tables.chunks(["a"]) == [["a"]]


def test_wrap_breaks_a_long_row_after_a_space_with_a_backslash_and_keeps_its_text() -> None:
    assert tables.wrap("1.101|short") == ["1.101|short"]
    assert tables.wrap("x" * 89) == ["x" * 89]
    assert tables.wrap("x" * 95) == ["x" * 89 + "\\", "x" * 6]
    row = "1.101|" + "palavra " * 20 + "fim"
    lines = tables.wrap(row)
    assert len(lines) > 1
    assert all(line.endswith("\\") for line in lines[:-1])
    assert not lines[-1].endswith("\\")
    assert all(len(tables.IND * 5) + len(line) <= tables.WIDTH for line in lines)
    assert "".join(line.removesuffix("\\") for line in lines) == row


def test_wrap_writes_a_trailing_space_as_an_escape_so_the_text_block_keeps_it() -> None:
    assert tables.wrap("1.101|a ") == ["1.101|a\\s"]
    assert tables.wrap("1.101|a  ") == ["1.101|a \\s"]


def test_row_table_writes_rows_as_text_blocks_with_absent_cells_empty() -> None:
    table = model.RowTable("demo.R1", ["code", "name"], [["1", "a"], ["2", None]], large=False)
    assert tables.row_table("ROWS", table) == [
        "  // demo.R1: code, name",
        "  static final List<String> ROWS =",
        "      List.of(",
        '          """',
        "          1|a",
        "          2|",
        '          """);',
        "",
    ]


def test_row_table_splits_rows_into_several_text_blocks(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tables, "CHUNK", 3)
    table = model.RowTable("demo.R1", ["code"], [["1"], ["2"]], large=False)
    lines = tables.row_table("ROWS", table)
    assert sum('"""' in line for line in lines) == 4
