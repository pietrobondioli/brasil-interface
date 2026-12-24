"""Tests for the CLI data backend: the table of bundled data tables, and the refusals it makes."""

import pytest

from tools.codegen import model
from tools.codegen.langs import rust_cli_data


def table(columns: list[str], rows: list[list[str | list[str] | None]]) -> model.RowTable:
    """Return a row table of the given shape."""
    return model.RowTable(rule="x.R1", columns=columns, rows=rows, large=True)


def test_render_lists_every_bundled_table_once() -> None:
    text = rust_cli_data.render(model.load())[rust_cli_data.OUT]
    names = [line.split('"')[1] for line in text.splitlines() if line.strip().startswith("name: ")]
    assert len(names) == len(set(names))
    assert "cbo" in names
    assert "cep-ranges" in names
    assert "service-item" in names


def test_render_reads_reused_tables_from_core_and_keeps_its_own_copy_of_cep_ranges() -> None:
    text = rust_cli_data.render(model.load())[rust_cli_data.OUT]
    assert "brasil_interface::generated_cbo_cbo::CBO_CBO" in text
    assert "brasil_interface::generated_ncm_ncm::NCM_NCM" in text
    assert "static CEP_RANGES_ROWS" in text
    assert "generated_cep_cep_ranges" not in text


def test_render_gives_the_cbo_notice_with_the_table() -> None:
    text = rust_cli_data.render(model.load())[rust_cli_data.OUT]
    assert 'notice: Some(include_str!("../../core/cbo.NOTICE.md")),' in text
    assert "notice: None," in text


def test_notice_path_is_none_without_a_notice() -> None:
    assert rust_cli_data.notice_path("states") is None


def test_notice_path_gives_the_banks_notice_copy_in_core() -> None:
    assert rust_cli_data.notice_path("banks") == "../../core/banks.NOTICE.md"


def test_render_refuses_a_notice_duty_without_a_notice(monkeypatch: pytest.MonkeyPatch) -> None:
    def no_notice(_stem: str) -> str | None:
        return None

    monkeypatch.setattr(rust_cli_data, "notice_path", no_notice)
    with pytest.raises(SystemExit, match="copy duty is a notice"):
        rust_cli_data.render(model.load())


def test_check_notice_does_not_read_the_word_notice_in_a_licence() -> None:
    raw: dict[str, object] = {"licence": "no notice required", "copyDuty": {"needs": "none", "reason": "r"}}
    rust_cli_data.check_notice("x", raw, None)


def test_notice_path_refuses_a_notice_with_no_copy_in_core(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(rust_cli_data, "CORE", "packages/rust/nowhere")
    with pytest.raises(SystemExit, match=r"cbo\.NOTICE\.md is in spec/data"):
        rust_cli_data.notice_path("cbo")


def test_check_columns_refuses_a_repeated_name() -> None:
    with pytest.raises(SystemExit, match="column names repeat"):
        rust_cli_data.check_columns("x", {"columns": ["a", "a"]})


def test_check_lists_refuses_a_semicolon_in_an_entry() -> None:
    with pytest.raises(SystemExit, match="holds `;`"):
        rust_cli_data.check_lists("x", table(["c"], [[["a;b"]]]))


def test_own_rows_refuses_a_missing_value() -> None:
    with pytest.raises(SystemExit, match="must hold text only"):
        rust_cli_data.own_rows("x", [[None]])


def test_own_rows_refuses_a_list() -> None:
    with pytest.raises(SystemExit, match="must hold text only"):
        rust_cli_data.own_rows("x", [[["a"]]])


def test_own_rows_writes_text_rows_as_a_static_and_a_reader() -> None:
    lines = rust_cli_data.own_rows("cepRanges", [["01000000", "", "settled"]])
    assert lines[2] == "static CEP_RANGES_ROWS: &[&[&str]] = &["
    assert lines[3] == '    &["01000000", "", "settled"],'
    assert lines[-3] == "fn cep_ranges_rows() -> Vec<Vec<Cell>> {"
