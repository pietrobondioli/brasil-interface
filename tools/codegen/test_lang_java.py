"""Tests for the Java backend: the branches the real spec does not reach, and the real output shape."""

import pytest

from tools.codegen import model
from tools.codegen.langs import java


def make_fn(
    op: str = "check",
    kind: str = "predicate",
    params: list[model.Param] | None = None,
    options: list[model.Option] | None = None,
    returns: str = "bool",
) -> model.Function:
    """Return a function with the given parameters and options."""
    return model.Function(
        id=f"demo.{op}",
        domain="demo",
        op=op,
        kind=kind,
        params=params if params is not None else [{"name": "value", "type": "string"}],
        options=options or [],
        returns=returns,
        errors=[],
        summary={"en": "Checks.", "pt-BR": "Confere."},
        rules=[],
        provenance="official",
        mcp_tool="validate",
    )


def make_domain(
    functions: list[model.Function] | None = None,
    types: dict[str, dict[str, str]] | None = None,
    data: dict[str, model.DataTable] | None = None,
) -> model.Domain:
    """Return a domain with the given functions, record types and data tables."""
    contract: model.Contract = {
        "title": {"en": "Demo"},
        "summary": {"en": "Demo."},
        "rules": [],
        "functions": {},
        "cases": [],
    }
    if data is not None:
        contract["data"] = data
    return model.Domain("demo", contract, functions or [], types or {})


def test_render_writes_the_three_generated_files_with_the_header() -> None:
    files = java.render(model.load())
    assert set(files) == {
        f"{java.OUT}/Generated.java",
        f"{java.OUT}/Pins.java",
        java.DATA_OUT,
    }
    for text in files.values():
        assert text.startswith(f"// {model.HEADER}\n\npackage br.com.brasilinterface")


def test_option_value_reads_an_enum_by_its_constant() -> None:
    option = model.Option("mode", "enum<permissive,strict>", "permissive")
    assert java.option_value(option) == 'Adapter.choice(o, "mode", Mode.class, Mode.PERMISSIVE)'


def test_option_value_reads_a_flag_with_its_default() -> None:
    assert java.option_value(model.Option(name="formatted", type="bool", default=False)) == (
        'Adapter.flag(o, "formatted", false)'
    )


def test_dispatch_file_skips_a_record_no_function_returns() -> None:
    domain = make_domain(
        [make_fn(kind="lookup", returns="record<Info>")],
        {"Info": {"uf": "string"}, "Unused": {"x": "string"}},
    )
    out = java.dispatch_file([domain])
    assert "infoJson(" in out
    assert "unusedJson(" not in out


def test_pin_fields_types_a_two_parameter_function_as_a_bi_function() -> None:
    params: list[model.Param] = [{"name": "a", "type": "string"}, {"name": "b", "type": "string"}]
    fn = make_fn(params=params)
    pins = java.pin_fields(make_domain(), fn)
    assert pins == [["  static final BiFunction<String, String, Boolean> DEMO_CHECK = Demo::check;"]]


def test_is_list_table_refuses_a_table_that_mixes_scalars_and_lists() -> None:
    block: model.DataTable = {"rule": "r", "values": {"a": "x", "b": ["y"]}}
    with pytest.raises(SystemExit, match="mixes scalar and list values"):
        java.is_list_table(block)


def test_is_list_table_is_true_only_for_list_values() -> None:
    assert java.is_list_table({"rule": "r", "values": {"a": ["x"], "b": ["y"]}})
    assert not java.is_list_table({"rule": "r", "values": {"a": "x"}})


def test_data_file_imports_list_only_when_a_table_has_lists() -> None:
    scalar = make_domain(data={"names": {"rule": "r", "values": {"1": "x"}}})
    assert "import java.util.List;" not in java.data_file([scalar])
    lists = make_domain(data={"regions": {"rule": "r", "values": {"1": ["x"]}}})
    assert "import java.util.List;" in java.data_file([lists])
