"""Tests for the Ruby backend: registry lines, table rows and the rendered files."""

from pathlib import Path

import pytest

from tools.codegen import model
from tools.codegen.langs import ruby


def make_fn(
    op: str = "check",
    kind: str = "predicate",
    params: list[model.Param] | None = None,
    options: list[model.Option] | None = None,
) -> model.Function:
    """Return a demo function with the given parameters and options."""
    return model.Function(
        id=f"demo.{op}",
        domain="demo",
        op=op,
        kind=kind,
        params=[{"name": "value", "type": "string"}] if params is None else params,
        options=options or [],
        returns="bool",
        errors=[],
        summary={"en": "Checks.", "pt-BR": "Confere."},
        rules=[],
        provenance="official",
        mcp_tool="validate",
    )


def make_domain(
    functions: list[model.Function], data: dict[str, model.DataTable] | None = None, kind: str = "predicate"
) -> model.Domain:
    """Return a demo domain. Its package is apis when `kind` is network, else core."""
    contract: model.Contract = {
        "title": {"en": "Demo"},
        "summary": {"en": "Demo."},
        "rules": [],
        "functions": {
            "demo.x": {
                "kind": kind,
                "summary": {"en": "Demo."},
                "params": [],
                "returns": {"en": "bool"},
                "rules": [],
                "errors": [],
            }
        },
        "cases": [],
    }
    if data is not None:
        contract["data"] = data
    return model.Domain("demo", contract, functions, {})


def test_entry_with_parameters_and_options_splats_both() -> None:
    fn = make_fn(options=[model.Option("obfuscate", "bool", default=False)])
    assert ruby.entry(make_domain([]), fn) == (
        '"demo.check" => [->(args, opts) { Demo.public_send(:check?, *args, **opts) }, 1, %w[obfuscate]]'
    )


def test_entry_turns_a_wire_enum_option_into_a_symbol() -> None:
    fn = make_fn(options=[model.Option("provider", "enum<viaCep,brasilApi>", default="viaCep")])
    assert ruby.entry(make_domain([], kind="network"), fn) == (
        '"demo.check" => [->(args, opts) { Demo.public_send(:check?, *args, '
        "**opts.to_h { |k, v| [k, (v.is_a?(String) && %i[provider].include?(k)) ? v.to_sym : v] }) }, 1, %w[provider]]"
    )


def test_core_enum_options_stay_strings() -> None:
    fn = make_fn(options=[model.Option("mode", "enum<permissive,strict>", default="strict")])
    assert "**opts)" in ruby.entry(make_domain([]), fn)


def test_entry_without_parameters_or_options_takes_no_arguments() -> None:
    fn = make_fn(kind="generate", op="make", params=[])
    assert ruby.entry(make_domain([]), fn) == '"demo.make" => [->(_args, _opts) { Demo.public_send(:make) }, 0, %w[]]'


def test_entry_passes_a_record_parameter_through_wire() -> None:
    fn = make_fn(params=[{"name": "input", "type": "record<PixInput>"}])
    assert ruby.entry(make_domain([]), fn) == (
        '"demo.check" => [->(args, _opts) { Demo.public_send(:check?, '
        'Wire.record("demo.check", Demo::PixInput, args[0])) }, 1, %w[]]'
    )


def test_method_drops_is_from_predicates_only() -> None:
    assert ruby.method(make_fn(op="isValidMobile")) == "valid_mobile?"
    assert ruby.method(make_fn(op="isValidMobile", kind="parse")) == "is_valid_mobile"


def test_registry_area_merges_its_entries_inside_its_modules_with_the_header() -> None:
    out = ruby.registry_area(
        ["BrasilInterface"], make_domain([make_fn(), make_fn(op="format", kind="format", params=[])])
    )
    assert out.startswith(f"{ruby.MAGIC}\n\n# {model.HEADER}\n\nmodule BrasilInterface\n")
    assert '    "demo.check" => [->(args, _opts)' in out
    assert '    "demo.format" => [->(_args, _opts)' in out
    assert "  REGISTRY.merge!({\n" in out
    assert out.endswith("  })\nend\n")


def test_registry_index_requires_one_area_per_line_and_freezes_the_registry() -> None:
    out = ruby.registry(["BrasilInterface"], [make_domain([make_fn()])])
    assert "REGISTRY = {}" in out
    assert 'require_relative "registry/demo"\n' in out
    assert '"demo.check"' not in out
    assert out.endswith("module BrasilInterface\n  REGISTRY.freeze\nend\n")


def test_two_domains_give_two_area_files_and_one_index_line_each() -> None:
    alpha = make_domain([make_fn()])
    beta = make_domain([make_fn()])
    alpha.id, beta.id = "alpha", "beta"
    files = ruby.render([alpha, beta])
    core = "packages/ruby/lib/brasil_interface/"
    assert f"{core}registry/alpha.rb" in files
    assert f"{core}registry/beta.rb" in files
    index = files[f"{core}registry.rb"].splitlines()
    assert [line for line in index if line.startswith("require_relative")] == [
        'require_relative "registry/alpha"',
        'require_relative "registry/beta"',
    ]


def test_key_table_types_an_empty_list_and_puts_the_comma_before_the_comment() -> None:
    table = model.KeyTable("demo.R1", {"1": ["DF", "GO"], "5": [], "7": "SP"})
    assert ruby.key_table("DEMO_T", table) == [
        "# demo.R1",
        "DEMO_T = {",
        '  "1" => ["DF", "GO"],',
        '  "5" => [], #: Array[String]',
        '  "7" => "SP"',
        "}",
        "DEMO_T.each_value(&:freeze).freeze",
    ]


def test_row_table_writes_snake_columns_and_nil_for_an_absent_cell() -> None:
    table = model.RowTable("demo.R2", ["uf", "validFrom"], [["SP", None], ["RJ", "2020-01-01"]], large=False)
    assert ruby.row_table("DEMO_T", table) == [
        "# demo.R2: uf, valid_from",
        "DEMO_T = [",
        '  ["SP", nil],',
        '  ["RJ", "2020-01-01"]',
        "]",
        "DEMO_T.each(&:freeze).freeze",
    ]


def test_tables_holds_key_and_small_row_tables_inside_the_tables_module() -> None:
    data: dict[str, model.DataTable] = {
        "regions": {"rule": "demo.R1", "values": {"1": ["DF"], "5": []}},
        "rows": {"rule": "demo.R2", "columns": ["uf", "source", "status"], "rows": [["SP", "src", "ok"]]},
    }
    out = ruby.tables(["BrasilInterface"], [make_domain([], data)])
    assert set(out) == {"tables.rb"}
    text = out["tables.rb"]
    assert text.startswith(f"{ruby.MAGIC}\n\n# {model.HEADER}\n\nmodule BrasilInterface\n  module Tables\n")
    assert "    DEMO_REGIONS = {\n" in text
    assert '      "1" => ["DF"],\n      "5" => [] #: Array[String]\n' in text
    assert "    DEMO_REGIONS.each_value(&:freeze).freeze\n" in text
    assert '      ["SP"]\n' in text
    assert "    DEMO_ROWS.each(&:freeze).freeze\n" in text


def test_tables_writes_a_large_table_to_its_own_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "spec/data").mkdir(parents=True)
    (tmp_path / "spec/data/big.json").write_text(
        '{"rule": "demo.R3", "columns": ["uf", "rule"], "rows": [["SP", "x"]]}'
    )
    monkeypatch.setattr(model, "ROOT", tmp_path)
    data: dict[str, model.DataTable] = {"big": {"rule": "demo.R3", "table": "data.big"}}
    out = ruby.tables(["BrasilInterface"], [make_domain([], data)])
    assert set(out) == {"tables.rb", "demo_big.rb"}
    assert "DEMO_BIG" not in out["tables.rb"]
    assert "    DEMO_BIG = [\n" in out["demo_big.rb"]
    assert "module Tables\n" in out["demo_big.rb"]


def test_render_writes_the_core_registry_and_tables() -> None:
    data: dict[str, model.DataTable] = {"regions": {"rule": "demo.R1", "values": {"1": ["DF"]}}}
    files = ruby.render([make_domain([make_fn()], data), make_domain([make_fn()], kind="network")])
    assert set(files) == {
        "packages/ruby/lib/brasil_interface/registry.rb",
        "packages/ruby/lib/brasil_interface/registry/demo.rb",
        "packages/ruby/lib/brasil_interface/tables.rb",
        "packages/ruby/apis/lib/brasil_interface/apis/registry.rb",
        "packages/ruby/apis/lib/brasil_interface/apis/registry/demo.rb",
    }


def test_render_writes_an_apis_domain_to_the_apis_gem_without_tables() -> None:
    files = ruby.render([make_domain([make_fn()]), make_domain([make_fn()], kind="network")])
    assert set(files) == {
        "packages/ruby/lib/brasil_interface/registry.rb",
        "packages/ruby/lib/brasil_interface/registry/demo.rb",
        "packages/ruby/apis/lib/brasil_interface/apis/registry.rb",
        "packages/ruby/apis/lib/brasil_interface/apis/registry/demo.rb",
    }
    assert (
        "module BrasilInterface\n  module Apis\n" in files["packages/ruby/apis/lib/brasil_interface/apis/registry.rb"]
    )
