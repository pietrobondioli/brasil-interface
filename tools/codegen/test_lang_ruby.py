"""Tests for the Ruby backend: registry lines, table rows and the rendered files."""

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


def make_domain(functions: list[model.Function], data: dict[str, model.DataTable] | None = None) -> model.Domain:
    """Return a demo domain with the given functions and data tables."""
    contract: model.Contract = {
        "title": {"en": "Demo"},
        "summary": {"en": "Demo."},
        "rules": [],
        "functions": {},
        "cases": [],
    }
    if data is not None:
        contract["data"] = data
    return model.Domain("demo", contract, functions, {})


def test_entry_with_parameters_and_options_splats_both() -> None:
    fn = make_fn(options=[model.Option("obfuscate", "bool", default=False)])
    assert ruby.entry(make_domain([]), fn) == (
        '    "demo.check" => [->(args, opts) { Demo.public_send(:check?, *args, **opts) }, %w[obfuscate]]'
    )


def test_entry_without_parameters_or_options_takes_no_arguments() -> None:
    fn = make_fn(kind="generate", op="make", params=[])
    assert ruby.entry(make_domain([]), fn) == '    "demo.make" => [->(_args, _opts) { Demo.public_send(:make) }, %w[]]'


def test_method_drops_is_from_predicates_only() -> None:
    assert ruby.method(make_fn(op="isValidMobile")) == "valid_mobile?"
    assert ruby.method(make_fn(op="isValidMobile", kind="parse")) == "is_valid_mobile"


def test_registry_is_a_frozen_hash_with_the_header_and_each_entry() -> None:
    out = ruby.registry([make_domain([make_fn(), make_fn(op="format", kind="format", params=[])])])
    assert out.startswith(f"{ruby.MAGIC}\n\n# {ruby.model.HEADER}\n")
    assert '    "demo.check" => [->(args, _opts)' in out
    assert '    "demo.format" => [->(_args, _opts)' in out
    assert out.endswith("  }\n  REGISTRY.freeze\nend\n")


def test_row_asserts_an_empty_list_and_puts_the_comma_before_the_comment() -> None:
    assert ruby.row("5", [], last=False) == '      "5" => [], #: Array[String]'
    assert ruby.row("8", [], last=True) == '      "8" => [] #: Array[String]'


def test_row_writes_a_value_and_a_comma_unless_last() -> None:
    assert ruby.row("1", ["DF", "GO"], last=False) == '      "1" => ["DF", "GO"],'
    assert ruby.row("01", "SP", last=True) == '      "01" => "SP"'


def test_tables_freezes_each_block_and_keeps_an_empty_list_typed() -> None:
    data: dict[str, model.DataTable] = {"regions": {"rule": "demo.R1", "values": {"1": ["DF"], "5": []}}}
    out = ruby.tables([make_domain([], data)])
    assert "    DEMO_REGIONS = {\n" in out
    assert '      "1" => ["DF"],\n      "5" => [] #: Array[String]\n' in out
    assert "    DEMO_REGIONS.each_value(&:freeze).freeze\n" in out


def test_tables_without_data_is_an_empty_module() -> None:
    assert ruby.tables([make_domain([])]).endswith("  module Tables\n  end\nend\n")


def test_render_writes_the_registry_and_the_tables() -> None:
    files = ruby.render([make_domain([make_fn()])])
    assert set(files) == {f"{ruby.OUT}/registry.rb", f"{ruby.OUT}/tables.rb"}
