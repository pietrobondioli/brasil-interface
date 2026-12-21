"""Tests for the Elixir backend: the branches the real spec does not reach, and its exact output."""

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


def make_domain(
    functions: list[model.Function],
    data: dict[str, model.DataTable] | None = None,
    domain_id: str = "demo",
) -> model.Domain:
    """Return a domain with the given functions and contract data tables."""
    contract: model.Contract = {
        "title": {"en": "Demo"},
        "summary": {"en": "Demo."},
        "rules": [],
        "functions": {},
        "cases": [],
    }
    if data is not None:
        contract["data"] = data
    return model.Domain(domain_id, contract, functions, {})


def test_fn_name_drops_is_from_predicates_and_snakes_the_rest() -> None:
    assert elixir.fn_name(make_fn(op="isValid")) == "valid?"
    assert elixir.fn_name(make_fn(op="check")) == "check?"
    assert elixir.fn_name(make_fn(op="getInfo", kind="lookup")) == "get_info"


def test_option_spec_is_boolean_or_the_enum_atoms() -> None:
    assert elixir.option_spec(model.Option("obfuscate", "bool", default=False)) == ":boolean"
    assert elixir.option_spec(model.Option("mode", "enum<permissive,strict>", "permissive")) == "[:permissive, :strict]"


def test_clause_passes_the_parameter_and_the_options() -> None:
    fn = make_fn(options=[model.Option("obfuscate", "bool", default=False)])
    lines = elixir.clause(make_domain([fn]), fn)
    assert lines[0] == '  def fetch("demo.check") do'
    assert lines[1] == "    {:ok, {fn [v], o -> Demo.check?(v, o) end, [obfuscate: :boolean]}}"


def test_clause_without_parameter_or_options_ignores_both() -> None:
    fn = make_fn(op="generate", kind="generate", params=[])
    lines = elixir.clause(make_domain([fn]), fn)
    assert lines[1] == "    {:ok, {fn [], _o -> Demo.generate() end, []}}"


def test_registry_has_one_alias_per_domain_and_a_fallback() -> None:
    domains = [make_domain([make_fn()]), make_domain([], domain_id="voter_id")]
    out = elixir.registry(domains)
    assert out.startswith(elixir.COPYRIGHT)
    assert "  alias BrasilInterface.Demo\n  alias BrasilInterface.VoterId\n" in out
    assert "  @spec fetch(String.t())" in out
    assert out.endswith("  def fetch(_id), do: :error\nend\n")


def test_value_spec_types_string_and_list_tables() -> None:
    assert elixir.value_spec("t", {"a": "x"}) == "String.t()"
    assert elixir.value_spec("t", {"a": ["x"], "b": []}) == "[String.t()]"


def test_value_spec_rejects_mixed_or_empty_tables() -> None:
    with pytest.raises(SystemExit, match="no elixir spec for data table t"):
        elixir.value_spec("t", {"a": "x", "b": ["y"]})
    with pytest.raises(SystemExit, match="no elixir spec for data table t"):
        elixir.value_spec("t", {})


def test_data_emits_a_spec_for_each_table() -> None:
    table: model.DataTable = {"rule": "r", "values": {"01": "SP"}}
    out = elixir.data([make_domain([], data={"uf": table})])
    assert "  @spec demo_uf() :: %{String.t() => String.t()}\n  def demo_uf do" in out
    assert '      "01" => "SP"' in out


def test_data_without_tables_is_an_empty_module() -> None:
    out = elixir.data([make_domain([])])
    assert "defmodule BrasilInterface.Data do" in out
    assert "@spec" not in out
    assert out.endswith("\nend\n")


def test_render_writes_both_files_under_the_library() -> None:
    files = elixir.render([make_domain([])])
    assert set(files) == {f"{elixir.OUT}/registry.ex", f"{elixir.OUT}/data.ex"}
