"""Tests for the C# backend: signature pins, the request registry, the data tables and their error exits."""

import pytest

from tools.codegen import model
from tools.codegen.langs import csharp


def make_fn(
    op: str = "check",
    params: list[model.Param] | None = None,
    options: list[model.Option] | None = None,
    returns: str = "bool",
) -> model.Function:
    """Return a predicate function with one string parameter unless params are given."""
    return model.Function(
        id=f"demo.{op}",
        domain="demo",
        op=op,
        kind="predicate",
        params=params if params is not None else [{"name": "value", "type": "string"}],
        options=options or [],
        returns=returns,
        errors=[],
        summary={"en": "Checks.", "pt-BR": "Checks."},
        rules=[],
        provenance="official",
        mcp_tool="validate",
    )


def make_domain(
    functions: list[model.Function] | None = None,
    data: dict[str, model.DataTable] | None = None,
) -> model.Domain:
    """Return a domain named demo with the given functions and `data` tables."""
    contract: model.Contract = {
        "title": {"en": "Demo"},
        "summary": {"en": "Demo."},
        "rules": [],
        "functions": {},
        "cases": [],
    }
    if data is not None:
        contract["data"] = data
    return model.Domain("demo", contract, functions or [], {})


def test_cs_type_maps_the_contract_types() -> None:
    assert csharp.cs_type("string") == "string"
    assert csharp.cs_type("bool") == "bool"
    assert csharp.cs_type("record<CpfInfo>") == "CpfInfo"


def test_cs_type_rejects_a_type_with_no_csharp_form() -> None:
    with pytest.raises(SystemExit, match="no C# type for blob"):
        csharp.cs_type("blob")


def test_param_type_makes_a_string_nullable_and_nothing_else() -> None:
    assert csharp.param_type("string") == "string?"
    assert csharp.param_type("bool") == "bool"


def test_option_type_is_bool_or_a_named_enum() -> None:
    assert csharp.option_type(model.Option(name="strict", type="bool", default=False)) == "bool"
    assert csharp.option_type(model.Option(name="format", type="enum<a,b>", default="a")) == "Format"


def test_option_type_rejects_a_type_with_no_csharp_form() -> None:
    with pytest.raises(SystemExit, match="option type int has no C# form"):
        csharp.option_type(model.Option(name="count", type="int", default=1))


def test_options_type_is_nested_in_the_domain_class() -> None:
    assert csharp.options_type(make_domain(), make_fn(op="isValid")) == "Demo.IsValidOptions"


def test_option_init_reads_a_flag_or_a_choice_from_the_request() -> None:
    flag = model.Option(name="obfuscate", type="bool", default=False)
    assert csharp.option_init(flag) == 'Obfuscate = Args.Flag(r, "obfuscate", false)'
    assert csharp.option_init(model.Option(name="format", type="enum<a,b>", default="a")) == (
        'Format = Args.Choice<Format>(r, "format", "a")'
    )


def test_call_passes_every_string_argument_and_the_options() -> None:
    fn = make_fn(
        params=[{"name": "value", "type": "string"}, {"name": "other", "type": "string"}],
        options=[model.Option(name="obfuscate", type="bool", default=False)],
    )
    assert csharp.call(make_domain(), fn) == (
        "Demo.Check(Args.Str(r, 0), Args.Str(r, 1), "
        'new Demo.CheckOptions { Obfuscate = Args.Flag(r, "obfuscate", false) })'
    )


def test_call_rejects_a_parameter_that_is_not_a_string() -> None:
    fn = make_fn(params=[{"name": "count", "type": "int"}])
    with pytest.raises(SystemExit, match="parameter type int has no C# form"):
        csharp.call(make_domain(), fn)


def test_pin_declares_a_delegate_with_the_contract_signature() -> None:
    fn = make_fn(options=[model.Option(name="obfuscate", type="bool", default=False)], returns="record<DemoInfo>")
    assert csharp.pin(make_domain(), fn) == [
        "internal delegate DemoInfo PinDemoCheck(string? value, Demo.CheckOptions? options);",
    ]


def test_pin_without_options_has_no_options_parameter() -> None:
    assert csharp.pin(make_domain(), make_fn()) == ["internal delegate bool PinDemoCheck(string? value);"]


def test_pin_field_converts_the_method_group_to_its_delegate() -> None:
    assert csharp.pin_field(make_domain(), make_fn()) == (
        "    internal static readonly PinDemoCheck DemoCheck = Demo.Check;"
    )


def test_render_file_registers_every_function_by_its_request_id() -> None:
    out = csharp.render_file([make_domain([make_fn()])])
    assert out.startswith(f"// {model.HEADER}\n")
    assert "internal delegate bool PinDemoCheck(string? value);" in out
    assert '            ["demo.check"] = r => Demo.Check(Args.Str(r, 0)),' in out


def test_is_list_table_is_true_only_for_a_table_of_lists() -> None:
    assert csharp.is_list_table({"rule": "r", "values": {"1": ["A"]}}) is True
    assert csharp.is_list_table({"rule": "r", "values": {"1": "A"}}) is False
    assert csharp.is_list_table({"rule": "r", "values": {}}) is False


def test_is_list_table_rejects_a_table_that_mixes_scalars_and_lists() -> None:
    with pytest.raises(SystemExit, match="mixes scalar and list values"):
        csharp.is_list_table({"rule": "r", "values": {"1": ["A"], "2": "B"}})


def test_cs_value_writes_a_list_or_a_scalar_as_a_csharp_literal() -> None:
    assert csharp.cs_value(["DF", "GO"]) == '["DF", "GO"]'
    assert csharp.cs_value([]) == "[]"
    assert csharp.cs_value("SP") == '"SP"'


def test_data_table_names_the_table_and_quotes_its_rule() -> None:
    lines = csharp.data_table(make_domain(), "ufCodes", {"rule": "demo.R1", "values": {"01": "SP"}})
    assert lines[0] == "    // demo.R1"
    assert lines[1] == "    internal static readonly IReadOnlyDictionary<string, string> DemoUfCodes ="
    assert lines[4] == '            ["01"] = "SP",'


def test_data_table_of_lists_is_typed_as_a_list_of_strings() -> None:
    lines = csharp.data_table(make_domain(), "regions", {"rule": "demo.R2", "values": {"1": ["DF"]}})
    assert "    internal static readonly IReadOnlyDictionary<string, IReadOnlyList<string>> DemoRegions =" in lines
    assert '            ["1"] = ["DF"],' in lines


def test_data_file_without_tables_is_an_empty_class() -> None:
    assert csharp.data_file([make_domain()]).endswith("internal static class Data\n{\n}\n")


def test_render_returns_the_library_and_eval_files() -> None:
    out = csharp.render([make_domain([make_fn()])])
    assert set(out) == {csharp.OUT, csharp.DATA_OUT}


def test_render_of_the_real_spec_matches_the_committed_csharp_files() -> None:
    out = csharp.render(model.load())
    for rel, text in out.items():
        assert (model.ROOT / rel).read_text() == text, rel
