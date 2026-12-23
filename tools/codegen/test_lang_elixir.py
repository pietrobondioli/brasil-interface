"""Tests for the Elixir backend: its branches, and its exact output for a small demo domain."""

import json
from pathlib import Path

import pytest

from tools.codegen import model
from tools.codegen.langs import elixir


def make_fn(
    op: str = "check",
    kind: str = "predicate",
    params: list[model.Param] | None = None,
    options: list[model.Option] | None = None,
) -> model.Function:
    """Return function demo.<op>; one string parameter unless `params` is given."""
    return model.Function(
        id=f"demo.{op}",
        domain="demo",
        op=op,
        kind=kind,
        params=[{"name": "value", "type": "string"}] if params is None else params,
        options=options or [],
        returns="bool",
        errors=[],
        summary={"en": "Checks.", "pt-BR": "Checks."},
        rules=[],
        provenance="official",
        mcp_tool="validate",
    )


NETWORK_FUNCTION: model.ContractFunction = {
    "kind": "network",
    "summary": {"en": "Lists."},
    "params": [],
    "returns": {"type": "list<Demo>"},
    "rules": [],
    "errors": [],
}


def make_domain(
    functions: list[model.Function],
    data: dict[str, model.DataTable] | None = None,
    domain_id: str = "demo",
    *,
    network: bool = False,
) -> model.Domain:
    """Return a domain with the given functions and contract data tables; `network` makes it an apis domain."""
    contract: model.Contract = {
        "title": {"en": "Demo"},
        "summary": {"en": "Demo."},
        "rules": [],
        "functions": {"list": NETWORK_FUNCTION} if network else {},
        "cases": [],
    }
    if data is not None:
        contract["data"] = data
    return model.Domain(domain_id, contract, functions, {})


def test_fn_name_drops_is_from_predicates_and_snakes_the_rest() -> None:
    assert elixir.fn_name(make_fn(op="isValid")) == "valid?"
    assert elixir.fn_name(make_fn(op="check")) == "check?"
    assert elixir.fn_name(make_fn(op="getInfo", kind="lookup")) == "get_info"


def test_option_spec_is_a_type_or_the_enum_atoms() -> None:
    assert elixir.option_spec(model.Option("obfuscate", "bool", default=False)) == ":boolean"
    assert elixir.option_spec(model.Option("timeout", "int", default=10)) == ":seconds"
    assert elixir.option_spec(model.Option("label", "string", default="")) == ":string"
    assert elixir.option_spec(model.Option("mode", "enum<permissive,strict>", "permissive")) == "[:permissive, :strict]"


def test_fit_keeps_a_short_line_and_breaks_a_long_one() -> None:
    assert elixir.fit("    x(", ["a", "b"], ")") == ["    x(a, b)"]
    long = "a" * 60
    assert elixir.fit("    x(", [long, long], ")") == ["    x(", f"      {long},", f"      {long}", "    )"]


def test_clause_passes_the_parameter_and_the_options() -> None:
    fn = make_fn(options=[model.Option("obfuscate", "bool", default=False)])
    text = "\n".join(elixir.clause(make_domain([fn]), fn))
    assert '  def fetch("demo.check") do' in text
    assert "    call = fn [value], o -> Demo.check?(value, o) end" in text
    assert "    {:ok, {call, [obfuscate: :boolean]}}" in text


def test_clause_without_parameter_or_options_ignores_both() -> None:
    fn = make_fn(op="generate", kind="generate", params=[])
    text = "\n".join(elixir.clause(make_domain([fn]), fn))
    assert "    call = fn [], _o -> Demo.generate() end" in text
    assert "    {:ok, {call, []}}" in text


def test_clause_wraps_the_call_when_the_head_is_too_wide() -> None:
    fn = make_fn(op="a" * 70 + "Check", options=[model.Option("obfuscate", "bool", default=False)])
    lines = elixir.clause(make_domain([fn]), fn)
    assert "    call = fn [value], o ->" in lines
    assert "      Demo." + elixir.fn_name(fn) + "(value, o)" in lines
    assert "    end" in lines


def test_clause_lists_options_one_per_line_when_they_are_wide() -> None:
    options = [model.Option(f"{chr(97 + i)}" * 30, "bool", default=False) for i in range(3)]
    fn = make_fn(options=options)
    lines = elixir.clause(make_domain([fn]), fn)
    assert lines[lines.index("    {:ok,") - 1] == ""
    assert "     {call," in lines
    assert "        " + options[0].name + ": :boolean," in lines
    assert "      ]}}" in lines


def test_clause_rebinds_a_record_parameter_to_its_struct_on_its_own_line() -> None:
    fn = make_fn(params=[{"name": "value", "type": "record<DemoInfo>"}])
    lines = elixir.clause(make_domain([fn]), fn)
    assert '      value = Wire.record("demo.check", Demo.Info, value, "value")' in lines


def test_registry_maps_each_domain_to_its_module_and_falls_back() -> None:
    domains = [make_domain([make_fn()]), make_domain([], domain_id="voter_id")]
    out = elixir.registry("BrasilInterface", domains)
    assert out.startswith(elixir.COPYRIGHT)
    assert '    "demo" => "Demo",\n    "voter_id" => "VoterId"\n  }' in out
    assert "      _other -> :error" in out
    assert "defmodule BrasilInterface.Registry.Demo" not in out
    assert "Wire" not in out
    assert "  def domains, do: Map.keys(@names)\nend\n" in out
    assert out.endswith("end\n")


def test_each_domain_has_its_own_registry_file_and_the_index_lists_it_once() -> None:
    domains = [make_domain([make_fn()]), make_domain([make_fn()], domain_id="voter_id")]
    files = elixir.render(domains)
    base = "packages/elixir/lib/brasil_interface"
    assert f"{base}/registry/demo.ex" in files
    assert f"{base}/registry/voter_id.ex" in files
    assert "defmodule BrasilInterface.Registry.VoterId do" in files[f"{base}/registry/voter_id.ex"]
    assert "Demo" not in files[f"{base}/registry/voter_id.ex"].split("defmodule")[1].split("\n")[0]
    index = files[f"{base}/registry.ex"]
    assert index.count('"demo" => "Demo"') == 1
    assert index.count('"voter_id" => "VoterId"') == 1
    assert "defmodule BrasilInterface.Registry.Demo" not in index


def test_domain_module_aliases_wire_only_when_a_clause_builds_a_record() -> None:
    fn = make_fn(params=[{"name": "value", "type": "record<DemoInfo>"}])
    assert "  alias BrasilInterface.Apis.Wire" in elixir.domain_file("BrasilInterface.Apis", make_domain([fn]))
    plain = elixir.domain_file("BrasilInterface.Apis", make_domain([make_fn()]))
    assert "  alias BrasilInterface.Apis.Wire" not in plain


def test_literal_is_json_or_nil() -> None:
    assert elixir.literal(None) == "nil"
    assert elixir.literal("é") == '"é"'
    assert elixir.literal(["a", None]) == '["a", null]'


def test_table_function_writes_a_key_table_as_a_map() -> None:
    table = model.KeyTable("r", {"01": "SP", "02": "RJ"})
    lines = elixir.table_function("uf", table)
    assert lines[1] == "  @spec uf() :: %{String.t() => String.t()}"
    assert '      "01" => "SP",' in lines
    assert '      "02" => "RJ"' in lines


def test_table_function_types_list_values_and_writes_nil_cells() -> None:
    lists = elixir.table_function("codes", model.KeyTable("r", {"a": ["x"]}))
    assert lists[1] == "  @spec codes() :: %{String.t() => [String.t()]}"
    rows = elixir.table_function("rows", model.RowTable("r", ["a", "b"], [["x", None], ["y", "z"]], large=False))
    assert "  @spec rows() :: [[String.t() | nil]]" in rows
    assert '      ["x", nil],' in rows
    assert '      ["y", "z"]' in rows


def test_table_function_breaks_a_wide_row_across_lines() -> None:
    wide = "w" * 50
    rows = elixir.table_function("rows", model.RowTable("r", ["a", "b"], [[wide, wide], ["y", "z"]], large=False))
    assert "      [" in rows
    assert "      ]," in rows
    assert f'        "{wide}",' in rows
    assert '      ["y", "z"]' in rows


def test_table_function_counts_the_comma_after_a_row_that_is_not_last() -> None:
    wide = "a" * 83  # 98 columns with the closing bracket: one line when last, wrapped when a comma follows
    rows = elixir.table_function("rows", model.RowTable("r", ["a", "b"], [[wide, "b"], [wide, "b"]], large=False))
    assert f'      ["{wide}", "b"]' in rows
    assert f'      ["{wide}", "b"],' not in rows
    assert "      ]," in rows


def test_data_emits_small_tables_as_functions_and_large_ones_as_modules(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "spec" / "data").mkdir(parents=True)
    big = {"rule": "r", "columns": ["code", "source"], "rows": [["01", "x"]]}
    (tmp_path / "spec" / "data" / "big.json").write_text(json.dumps(big))
    monkeypatch.setattr(model, "ROOT", tmp_path)
    data: dict[str, model.DataTable] = {
        "uf": {"rule": "r", "values": {"01": "SP"}},
        "big": {"rule": "r", "table": "data.big"},
        "rows": {"rule": "r", "columns": ["code", "source"], "rows": [["01", "x"]]},
    }
    out = elixir.data("BrasilInterface", [make_domain([], data=data)])
    assert set(out) == {"data.ex", "data/demo_big.ex"}
    assert "  @spec demo_uf() :: %{String.t() => String.t()}\n  def demo_uf do" in out["data.ex"]
    assert "  def demo_rows do" in out["data.ex"]
    assert "defmodule BrasilInterface.Data.DemoBig do" in out["data/demo_big.ex"]


def test_data_without_tables_is_an_empty_module() -> None:
    out = elixir.data("BrasilInterface", [make_domain([])])
    assert set(out) == {"data.ex"}
    assert "defmodule BrasilInterface.Data do" in out["data.ex"]
    assert "@spec" not in out["data.ex"]
    assert out["data.ex"].endswith("\nend\n")


def test_render_writes_each_project_under_its_folder() -> None:
    core = make_domain([], data={"uf": {"rule": "r", "values": {"01": "SP"}}})
    apis = make_domain([], domain_id="ibge", network=True)
    files = elixir.render([core, apis])
    assert set(files) == {
        "packages/elixir/lib/brasil_interface/registry.ex",
        "packages/elixir/lib/brasil_interface/registry/demo.ex",
        "packages/elixir/lib/brasil_interface/data.ex",
        "packages/elixir/apis/lib/brasil_interface/apis/registry.ex",
        "packages/elixir/apis/lib/brasil_interface/apis/registry/ibge.ex",
    }
