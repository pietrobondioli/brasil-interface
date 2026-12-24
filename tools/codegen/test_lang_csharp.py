"""Tests for the C# backend: signature pins, the request registry and the data tables."""

import json
from dataclasses import replace
from pathlib import Path
from typing import cast

import pytest

from tools.codegen import model
from tools.codegen.langs import csharp

CORE = csharp.PACKAGES["core"]
APIS = csharp.PACKAGES["apis"]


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
    data: dict[str, object] | None = None,
    *,
    network: bool = False,
) -> model.Domain:
    """Return a domain named demo. Its one function is a network call when `network` is set (apis package)."""
    contract: dict[str, object] = {
        "title": {"en": "Demo"},
        "summary": {"en": "Demo."},
        "rules": [],
        "functions": {"demo.check": {"kind": "network" if network else "predicate"}},
        "cases": [],
    }
    if data is not None:
        contract["data"] = data
    return model.Domain("demo", cast("model.Contract", contract), functions or [], {})


def test_cs_type_maps_scalars_lists_optionals_and_records() -> None:
    assert csharp.cs_type("string") == "string"
    assert csharp.cs_type("int") == "long"
    assert csharp.cs_type("list<string>") == "IReadOnlyList<string>"
    assert csharp.cs_type("optional<record<CpfInfo>>") == "CpfInfo?"
    assert csharp.cs_type("record<CpfInfo>") == "CpfInfo"


def test_cs_type_rejects_a_type_with_no_csharp_form() -> None:
    with pytest.raises(SystemExit, match="no C# type for blob"):
        csharp.cs_type("blob")


def test_param_type_makes_references_nullable_and_scalars_plain() -> None:
    assert csharp.param_type("string") == "string?"
    assert csharp.param_type("record<CpfInfo>") == "CpfInfo?"
    assert csharp.param_type("int") == "long"
    assert csharp.param_type("bool") == "bool"


def test_method_ends_in_async_only_for_a_client() -> None:
    fn = make_fn(op="isValid")
    assert csharp.method(CORE, fn) == "IsValid"
    assert csharp.method(APIS, fn) == "IsValidAsync"


def test_options_type_is_nested_for_core_and_shared_for_a_client() -> None:
    fn = make_fn(op="isValid")
    assert csharp.options_type(CORE, make_domain(), fn) == "Demo.IsValidOptions"
    assert csharp.options_type(APIS, make_domain(), fn) == "ClientOptions"


def test_options_type_of_a_client_depends_on_whether_it_has_an_option_of_its_own() -> None:
    client_only = make_fn(op="getInfo", options=[model.Option(name="baseUrl", type="string", default="")])
    own = make_fn(
        op="getInfo",
        options=[model.Option(name="provider", type="enum<viaCep,brasilApi>", default="viaCep"), *client_only.options],
    )
    assert csharp.options_type(APIS, make_domain(), client_only) == "ClientOptions"
    assert csharp.options_type(APIS, make_domain(), own) == "Demo.GetInfoOptions"


def test_option_init_reads_each_option_type_from_the_request() -> None:
    assert csharp.option_init(model.Option(name="obfuscate", type="bool", default=False)) == (
        'Obfuscate = Args.Flag(r, "obfuscate", false)'
    )
    assert csharp.option_init(model.Option(name="format", type="enum<a,b>", default="a")) == (
        'Format = Args.Choice<Format>(r, "format", "a")'
    )
    assert csharp.option_init(model.Option(name="maxAge", type="int", default=30)) == (
        'MaxAge = Args.Seconds(r, "maxAge", 30)'
    )
    assert csharp.option_init(model.Option(name="baseUrl", type="string", default="https://x")) == (
        'BaseUrl = Args.Url(r, "baseUrl")'
    )
    assert csharp.option_init(model.Option(name="label", type="string", default="")) == (
        'Label = Args.Text(r, "label")'
    )


def test_argument_reads_a_record_an_int_or_a_string_by_position() -> None:
    d = make_domain()
    assert csharp.argument(d, {"name": "x", "type": "record<CpfInfo>"}, 0) == "Args.Record<CpfInfo>(r, 0)"
    assert csharp.argument(d, {"name": "count", "type": "int"}, 1) == "Args.Whole(r, 1)"
    assert csharp.argument(d, {"name": "value", "type": "string"}, 2) == "Args.Str(r, 2)"


def test_argument_named_uf_gives_its_domain_rule() -> None:
    assert csharp.argument(make_domain(), {"name": "uf", "type": "uf"}, 1) == 'Args.UfArg(r, 1, "C-NORM-9")'
    state = replace(make_domain(), id="state")
    assert csharp.argument(state, {"name": "uf", "type": "uf"}, 0) == 'Args.UfArg(r, 0, "state.R5")'


def test_entry_reads_the_options_before_the_arguments() -> None:
    fn = make_fn(
        params=[{"name": "value", "type": "string"}, {"name": "count", "type": "int"}],
        options=[model.Option(name="obfuscate", type="bool", default=False)],
    )
    assert csharp.entry(CORE, make_domain(), fn) == (
        '            ["demo.check"] = r =>\n'
        "            {\n"
        '                var options = new Demo.CheckOptions { Obfuscate = Args.Flag(r, "obfuscate", false) };\n'
        "                return Demo.Check(Args.Str(r, 0), Args.Whole(r, 1), options);\n"
        "            },"
    )


def test_entry_of_a_client_takes_client_options_and_awaits() -> None:
    fn = make_fn(options=[model.Option(name="baseUrl", type="string", default="")])
    assert csharp.entry(APIS, make_domain(), fn) == (
        '            ["demo.check"] = async r =>\n'
        "            {\n"
        '                var options = new ClientOptions { BaseUrl = Args.Url(r, "baseUrl") };\n'
        "                return await Demo.CheckAsync(Args.Str(r, 0), options).ConfigureAwait(false);\n"
        "            },"
    )
    assert csharp.entry(APIS, make_domain(), make_fn()) == (
        '            ["demo.check"] = async r => await Demo.CheckAsync(Args.Str(r, 0)).ConfigureAwait(false),'
    )


def test_declared_options_lists_each_function_sorted_by_id_with_its_option_names() -> None:
    zeta = make_fn(
        op="zeta",
        options=[
            model.Option(name="obfuscate", type="bool", default=False),
            model.Option(name="baseUrl", type="string", default=""),
        ],
    )
    alpha = make_fn(op="alpha")
    assert csharp.declared_options([(make_domain(), zeta), (make_domain(), alpha)]) == [
        "    // The option names each function declares: any other key is invalid_argument (C-OPT-1).",
        "    internal static readonly IReadOnlyDictionary<string, IReadOnlyList<string>> DeclaredOptions =",
        "        new Dictionary<string, IReadOnlyList<string>>",
        "        {",
        '            ["demo.alpha"] = [],',
        '            ["demo.zeta"] = ["baseUrl", "obfuscate"],',
        "        };",
        "",
    ]


def test_entry_registers_a_core_call_and_an_awaited_client_call() -> None:
    assert csharp.entry(CORE, make_domain(), make_fn()) == (
        '            ["demo.check"] = r => Demo.Check(Args.Str(r, 0)),'
    )
    assert csharp.entry(APIS, make_domain(), make_fn()) == (
        '            ["demo.check"] = async r => await Demo.CheckAsync(Args.Str(r, 0)).ConfigureAwait(false),'
    )


def test_pins_give_a_delegate_and_field_for_each_overload() -> None:
    fn = make_fn(options=[model.Option(name="obfuscate", type="bool", default=False)], returns="record<DemoInfo>")
    assert csharp.pins(CORE, make_domain(), fn) == [
        (
            "internal delegate DemoInfo PinDemoCheck(string? value);",
            "    internal static readonly PinDemoCheck DemoCheck = Demo.Check;",
        ),
        (
            "internal delegate DemoInfo PinDemoCheckWithOptions(string? value, Demo.CheckOptions? options);",
            "    internal static readonly PinDemoCheckWithOptions DemoCheckWithOptions = Demo.Check;",
        ),
    ]


def test_pins_of_a_client_return_tasks_and_take_client_options() -> None:
    fn = make_fn(options=[model.Option(name="baseUrl", type="string", default="")], returns="list<record<DemoInfo>>")
    assert csharp.pins(APIS, make_domain(), fn) == [
        (
            "internal delegate Task<IReadOnlyList<DemoInfo>> PinDemoCheck(string? value);",
            "    internal static readonly PinDemoCheck DemoCheck = Demo.CheckAsync;",
        ),
        (
            (
                "internal delegate Task<IReadOnlyList<DemoInfo>> PinDemoCheckWithOptions("
                "string? value, ClientOptions? options);"
            ),
            "    internal static readonly PinDemoCheckWithOptions DemoCheckWithOptions = Demo.CheckAsync;",
        ),
    ]


def test_pins_of_a_client_with_an_option_of_its_own_take_that_record() -> None:
    fn = make_fn(options=[model.Option(name="provider", type="enum<viaCep,brasilApi>", default="viaCep")])
    assert csharp.pins(APIS, make_domain(), fn)[1] == (
        "internal delegate Task<bool> PinDemoCheckWithOptions(string? value, Demo.CheckOptions? options);",
        "    internal static readonly PinDemoCheckWithOptions DemoCheckWithOptions = Demo.CheckAsync;",
    )


def test_pins_of_a_function_without_options_are_one_pair() -> None:
    assert csharp.pins(CORE, make_domain(), make_fn()) == [
        (
            "internal delegate bool PinDemoCheck(string? value);",
            "    internal static readonly PinDemoCheck DemoCheck = Demo.Check;",
        ),
    ]


def test_area_registry_of_core_has_no_tasks_and_registers_by_request_id() -> None:
    out = csharp.area_registry(CORE, make_domain([make_fn()]))
    assert out.startswith(f"// {model.HEADER}\n")
    assert "using System.Threading.Tasks;" not in out
    assert "internal static class DemoRegistry" in out
    assert "Func<JsonElement, object?>" in out
    assert '            ["demo.check"] = r => Demo.Check(Args.Str(r, 0)),' in out


def test_area_registry_of_a_client_package_uses_tasks() -> None:
    out = csharp.area_registry(APIS, make_domain([make_fn()], network=True))
    assert "using System.Threading.Tasks;" in out
    assert "Func<JsonElement, Task<object?>>" in out
    assert '["demo.check"] = async r => await Demo.CheckAsync(Args.Str(r, 0)).ConfigureAwait(false),' in out


def test_area_pins_declare_the_delegates_and_the_partial_fields_of_one_domain() -> None:
    out = csharp.area_pins(CORE, make_domain([make_fn()]))
    assert "internal delegate bool PinDemoCheck(string? value);" in out
    assert "internal static partial class Pins" in out
    assert "    internal static readonly PinDemoCheck DemoCheck = Demo.Check;" in out


def test_index_joins_one_registry_per_domain_with_a_comma_between_them() -> None:
    bank = model.Domain("bank", make_domain().contract, [replace(make_fn(), id="bank.check", domain="bank")], {})
    cpf = model.Domain("cpf", make_domain().contract, [replace(make_fn(), id="cpf.check", domain="cpf")], {})
    out = csharp.index_file(CORE, [bank, cpf])
    assert "internal static class Registry" in out
    assert "            BankRegistry.Calls," in out.splitlines()
    assert "            CpfRegistry.Calls" in out.splitlines()
    assert "            CpfRegistry.DeclaredOptions" in out.splitlines()


def test_cs_value_writes_text_lists_and_null_as_csharp_literals() -> None:
    assert csharp.cs_value(["DF", "GO"]) == '["DF", "GO"]'
    assert csharp.cs_value([]) == "[]"
    assert csharp.cs_value("SP") == '"SP"'
    assert csharp.cs_value('a"b') == '"a\\"b"'
    assert csharp.cs_value("Ç") == '"Ç"'
    assert csharp.cs_value(None) == "null"


def test_key_table_is_a_dictionary_of_text_or_of_lists() -> None:
    assert csharp.key_table("DemoUf", model.KeyTable("demo.R1", {"01": "SP"})) == [
        "    // demo.R1",
        "    internal static readonly IReadOnlyDictionary<string, string> DemoUf =",
        "        new Dictionary<string, string>",
        "        {",
        '            ["01"] = "SP",',
        "        };",
        "",
    ]
    lists = csharp.key_table("DemoRegions", model.KeyTable("demo.R2", {"1": ["DF"]}))
    assert "    internal static readonly IReadOnlyDictionary<string, IReadOnlyList<string>> DemoRegions =" in lists
    assert '            ["1"] = ["DF"],' in lists


def test_row_table_is_a_list_of_row_records_with_null_for_an_absent_cell() -> None:
    rows = model.RowTable(rule="demo.R3", columns=["code", "name"], rows=[["1", None], ["2", "B"]], large=False)
    assert csharp.row_table("DemoCodes", rows) == [
        "    // demo.R3",
        "    internal static readonly IReadOnlyList<DemoCodesRow> DemoCodes =",
        "    [",
        '        new("1", null),',
        '        new("2", "B"),',
        "    ];",
        "",
    ]


def test_row_record_makes_a_column_nullable_only_when_a_row_lacks_it() -> None:
    rows = model.RowTable(rule="demo.R3", columns=["code", "name"], rows=[["1", None], ["2", "B"]], large=False)
    assert csharp.row_record("DemoCodes", rows) == "internal sealed record DemoCodesRow(string Code, string? Name);"


def test_large_table_is_one_raw_line_per_row_with_bars_between_cells() -> None:
    rows = model.RowTable(rule="demo.R9", columns=["code", "name"], rows=[["1", None], ["2", "B"]], large=True)
    assert csharp.large_table("Rows", rows) == [
        "    // demo.R9: code, name",
        '    internal const string Rows = """',
        "        1|",
        "        2|B",
        '        """;',
        "",
    ]


def test_data_file_wraps_records_and_body_in_one_static_class() -> None:
    text = csharp.data_file(CORE, "Data", ["    x", ""], ["internal sealed record R();"])
    assert text.startswith(f"// {model.HEADER}\n#nullable enable\n\nnamespace BrasilInterface;\n\n")
    assert "internal sealed record R();\n\n/// <summary>" in text
    assert text.endswith("internal static class Data\n{\n    x\n}\n")


def test_data_writes_small_tables_to_one_file_and_each_large_one_to_its_own(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    data_dir = tmp_path / "spec" / "data"
    data_dir.mkdir(parents=True)
    big = {"rule": "demo.R9", "columns": ["code", "source"], "rows": [["1", "src"]]}
    (data_dir / "big.json").write_text(json.dumps(big))
    monkeypatch.setattr(model, "ROOT", tmp_path)
    domain = make_domain(
        data={
            "uf": {"rule": "demo.R1", "values": {"01": "SP"}},
            "codes": {"rule": "demo.R2", "columns": ["code"], "rows": [["1"]]},
            "big": {"rule": "demo.R9", "table": "data.big"},
        },
    )
    out = csharp.data(CORE, [domain])
    assert sorted(out) == ["Data.g.cs", "DemoBigData.g.cs"]
    small = out["Data.g.cs"]
    assert "IReadOnlyDictionary<string, string> DemoUf =" in small
    assert "internal sealed record DemoCodesRow(string Code);" in small
    assert "internal static readonly IReadOnlyList<DemoCodesRow> DemoCodes =" in small
    assert 'internal const string Rows = """' in out["DemoBigData.g.cs"]
    assert "src" not in out["DemoBigData.g.cs"]


def test_render_writes_each_package_and_its_tables_only_where_it_has_some() -> None:
    core = make_domain([make_fn()], data={"uf": {"rule": "demo.R1", "values": {"01": "SP"}}})
    apis = make_domain([make_fn()], network=True)
    assert sorted(csharp.render([core, apis])) == [
        "packages/csharp/apis/eval/BrasilInterface.Apis.Eval/Generated.Demo.g.cs",
        "packages/csharp/apis/eval/BrasilInterface.Apis.Eval/Generated.g.cs",
        "packages/csharp/apis/eval/BrasilInterface.Apis.Eval/Pins.Demo.g.cs",
        "packages/csharp/eval/BrasilInterface.Eval/Generated.Demo.g.cs",
        "packages/csharp/eval/BrasilInterface.Eval/Generated.g.cs",
        "packages/csharp/eval/BrasilInterface.Eval/Pins.Demo.g.cs",
        "packages/csharp/src/BrasilInterface/Data.g.cs",
    ]


def test_render_of_the_real_spec_matches_the_committed_csharp_files() -> None:
    out = csharp.render(model.load())
    for rel, text in out.items():
        assert (model.ROOT / rel).read_text() == text, rel
