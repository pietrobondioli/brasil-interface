"""Tests for the Go backend (tools/codegen/langs/go.py): pins, the request registry, data tables and the files.

The spec tree is a temporary one whose naming.json names both Go modules, so the tests do not depend on the real
spec. Assertions on the generated header are left out: its wording is the codegen's to change.
"""

import json
from dataclasses import replace
from pathlib import Path
from typing import cast

import pytest

from tools.codegen import model
from tools.codegen.langs import go

CORE = "example.com/brasil/packages/go/brasilinterface"
APIS = "example.com/brasil/packages/go/brasilinterface-apis"


# The client options every apis call declares (C-NET-5).
CLIENT = [
    model.Option("baseUrl", "string", default=""),
    model.Option("timeout", "int", default=10),
    model.Option("userAgent", "string", default=""),
]


def check_fn() -> model.Function:
    """Return a predicate with one string parameter, no options and no errors."""
    return model.Function(
        id="demo.check",
        domain="demo",
        op="check",
        kind="predicate",
        params=[{"name": "value", "type": "string"}],
        options=[],
        returns="bool",
        errors=[],
        summary={"en": "Checks.", "pt-BR": "Confere."},
        rules=[],
        provenance="official",
        mcp_tool="validate",
    )


def fn(**changes: object) -> model.Function:
    """Return the demo predicate with some fields changed."""
    return replace(check_fn(), **changes)


def make_domain(
    functions: list[model.Function],
    package: str = "core",
    data: dict[str, object] | None = None,
    domain_id: str = "demo",
) -> model.Domain:
    """Return a domain whose one function is a network call for apis and a predicate otherwise."""
    kind = "network" if package == "apis" else "predicate"
    contract: dict[str, object] = {
        "title": {"en": "Demo"},
        "summary": {"en": "Demo."},
        "rules": [],
        "functions": {"check": {"kind": kind}},
        "cases": [],
    }
    if data is not None:
        contract["data"] = data
    return model.Domain(domain_id, cast("model.Contract", contract), functions, {})


@pytest.fixture
def spec_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Return a spec tree whose naming.json names both Go modules."""
    (tmp_path / "spec/conventions").mkdir(parents=True)
    naming = {"languages": {"go": {"package": {"core": CORE, "apis": APIS}}}}
    (tmp_path / "spec/conventions/naming.json").write_text(json.dumps(naming))
    monkeypatch.setattr(model, "ROOT", tmp_path)
    return tmp_path


@pytest.mark.usefixtures("spec_root")
def test_module_path_is_the_module_named_in_naming_json() -> None:
    assert go.module_path("core") == CORE
    assert go.module_path("apis") == APIS


@pytest.mark.usefixtures("spec_root")
def test_folder_is_the_last_element_of_the_module_path() -> None:
    assert go.folder("core") == "packages/go/brasilinterface"
    assert go.folder("apis") == "packages/go/brasilinterface-apis"


def test_pkg_and_option_type_name_the_package_and_its_option() -> None:
    core = make_domain([check_fn()])
    assert go.pkg(core) == "demo"
    assert go.option_type(core, check_fn()) == "demo.CheckOption"
    net = make_domain([check_fn()], "apis")
    assert go.option_type(net, check_fn()) == "apis.Option"


def test_go_type_maps_scalars_lists_and_records() -> None:
    d = make_domain([])
    assert go.go_type(d, "string") == "string"
    assert go.go_type(d, "decimal") == "string"
    assert go.go_type(d, "int") == "int64"
    assert go.go_type(d, "list<string>") == "[]string"
    assert go.go_type(d, "list<DemoInfo>") == "[]demo.Info"
    assert go.go_type(d, "record<DemoInfo>") == "demo.Info"
    assert go.go_type(d, "DemoInfo") == "demo.Info"


@pytest.mark.parametrize("bad", ["blob", "optional<string>"])
def test_go_type_rejects_a_type_with_no_go_form(bad: str) -> None:
    with pytest.raises(SystemExit, match=f"no Go type for {bad} in demo"):
        go.go_type(make_domain([]), bad)


def test_result_types_for_a_plain_return() -> None:
    d = make_domain([])
    assert go.result_types(d, check_fn()) == ["bool"]
    fallible = fn(kind="lookup", returns="record<DemoInfo>", errors=["demo.E1"])
    assert go.result_types(d, fallible) == ["demo.Info", "error"]


def test_result_types_for_an_optional_return() -> None:
    d = make_domain([])
    plain = fn(kind="lookup", returns="optional<record<DemoInfo>>")
    assert go.result_types(d, plain) == ["demo.Info", "bool"]
    fallible = fn(kind="lookup", returns="optional<record<DemoInfo>>", errors=["demo.E1"])
    assert go.result_types(d, fallible) == ["*demo.Info", "error"]


def test_pin_adds_the_options_variadic_and_the_error_result() -> None:
    f = fn(
        options=[model.Option("obfuscate", "bool", default=False)],
        kind="generate",
        returns="string",
        errors=["demo.E1"],
    )
    assert go.pin(make_domain([f]), f) == ("func(string, ...demo.CheckOption) (string, error)", "demo.Check")


def test_pin_of_a_network_call_takes_the_context_and_the_shared_option() -> None:
    f = fn(options=CLIENT, kind="network", returns="bool")
    assert go.pin(make_domain([f], "apis"), f) == ("func(context.Context, string, ...apis.Option) bool", "demo.Check")


def test_pin_block_pads_every_signature_to_one_width() -> None:
    short = make_domain([check_fn()], domain_id="a")
    long = make_domain([fn(kind="generate", returns="string", errors=["demo.E1"])], domain_id="b")
    lines = go.pin_block([short, long])
    assert lines[0] == "var ("
    assert lines[-1] == ")"
    columns = {line.index(" = ") for line in lines[1:-1]}
    assert len(columns) == 1


def test_with_name_prefixes_the_function_only_when_two_share_the_option() -> None:
    mode = model.Option("mode", "enum<a,b>", "a")
    lone = fn(options=[mode])
    d = make_domain([lone])
    assert go.with_name(d, lone, mode) == "demo.WithMode"
    other = fn(id="demo.other", op="other", options=[mode])
    shared = make_domain([lone, other])
    assert go.with_name(shared, lone, mode) == "demo.CheckWithMode"


def test_option_lines_for_a_bool_reads_it_with_its_with_function() -> None:
    f = fn(options=[model.Option("strict", "bool", default=False)])
    assert go.option_lines(make_domain([f]), f) == [
        'opts, err := boolOpts(o, "strict", demo.WithStrict)',
        "if err != nil {",
        "return nil, err",
        "}",
    ]


def test_option_lines_for_a_string_uses_stringopts() -> None:
    f = fn(options=[model.Option("name", "string", default="")])
    assert go.option_lines(make_domain([f]), f)[0] == 'opts, err := stringOpts(o, "name", demo.WithName)'


def test_option_lines_for_a_uf_uses_ufopts() -> None:
    f = fn(options=[model.Option("uf", "string", default="")])
    assert go.option_lines(make_domain([f]), f)[0] == "opts, err := ufOpts(o, demo.WithUf)"


def test_option_lines_for_an_enum_maps_one_entry_per_line_and_aligns_them() -> None:
    f = fn(options=[model.Option("mode", "enum<permissive,strict>", "permissive")])
    assert go.option_lines(make_domain([f]), f)[:5] == [
        'opts, err := enumOpts(o, "mode", map[string]demo.Mode{',
        '"permissive": demo.ModePermissive,',
        '"strict":     demo.ModeStrict,',
        "}, demo.WithMode)",
        "if err != nil {",
    ]


def test_option_lines_of_a_network_call_are_the_client_options() -> None:
    f = fn(options=[model.Option("timeout", "int", default=10)], kind="network")
    assert go.option_lines(make_domain([f], "apis"), f) == [
        "opts, err := clientOpts(o)",
        "if err != nil {",
        "return nil, err",
        "}",
    ]


def test_option_lines_read_every_option_and_append_the_rest() -> None:
    f = fn(options=[model.Option("a", "bool", default=False), model.Option("b", "bool", default=False)])
    lines = go.option_lines(make_domain([f]), f)
    assert 'opts, err := boolOpts(o, "a", demo.WithA)' in lines
    assert 'opts1, err := boolOpts(o, "b", demo.WithB)' in lines
    assert "opts = append(opts, opts1...)" in lines


def test_adapter_without_arguments_or_options_ignores_both() -> None:
    f = fn(params=[])
    assert go.adapter(make_domain([f]), f) == [
        '"demo.check": func(_ []any, _ map[string]any) (any, error) {',
        "return demo.Check(), nil",
        "},",
    ]


def test_adapter_reads_an_option_first_then_an_argument_into_a_fallible_call() -> None:
    f = fn(
        options=[model.Option("strict", "bool", default=False)],
        kind="generate",
        returns="string",
        errors=["demo.E1"],
    )
    assert go.adapter(make_domain([f]), f) == [
        '"demo.check": func(a []any, o map[string]any) (any, error) {',
        'opts, err := boolOpts(o, "strict", demo.WithStrict)',
        "if err != nil {",
        "return nil, err",
        "}",
        "v0, err := argString(a, 0)",
        "if err != nil {",
        "return nil, err",
        "}",
        "return demo.Check(v0, opts...)",
        "},",
    ]


def test_adapter_reads_an_int_and_a_uf_with_their_readers() -> None:
    f = fn(params=[{"name": "n", "type": "int"}, {"name": "uf", "type": "string"}])
    lines = go.adapter(make_domain([f]), f)
    assert "v0, err := argInt(a, 0)" in lines
    assert 'v1, err := argUF(a, 1, "C-NORM-9")' in lines
    assert lines[-2] == "return demo.Check(v0, v1), nil"


def test_adapter_of_an_optional_bool_reports_absence_as_nil() -> None:
    f = fn(kind="lookup", returns="optional<bool>")
    lines = go.adapter(make_domain([f]), f)
    assert lines[-6:] == ["v, ok := demo.Check(v0)", "if !ok {", "return nil, nil", "}", "return v, nil", "},"]


def test_adapter_of_a_network_call_passes_the_context_and_the_options() -> None:
    f = fn(options=CLIENT, kind="network", returns="bool")
    lines = go.adapter(make_domain([f], "apis"), f)
    assert "opts, err := clientOpts(o)" in lines
    assert lines[-2] == "return demo.Check(context.Background(), v0, opts...), nil"


def test_registry_file_copies_each_function_into_the_shared_map_at_init() -> None:
    text = go.registry_file("core", make_domain([check_fn()]))
    assert "func init() {\n" in text
    assert "\tmaps.Copy(registry, map[string]entry{\n" in text
    assert '"demo.check": func(a []any, _ map[string]any) (any, error) {' in text


def test_option_keys_list_each_declared_key_sorted_and_empty_for_none() -> None:
    f = fn(options=[model.Option("obfuscate", "bool", default=False), model.Option("formatted", "bool", default=False)])
    lines = go.option_keys(make_domain([f, fn(id="demo.other", op="other")]))
    assert lines == ['"demo.check": {"formatted", "obfuscate"},', '"demo.other": {},']


def test_option_keys_of_apis_name_the_client_options_once() -> None:
    lines = go.option_keys(make_domain([fn(options=CLIENT, kind="network")], "apis"))
    assert lines == ['"demo.check": clientOptionKeys,']
    assert 'var clientOptionKeys = []string{"baseUrl", "timeout", "userAgent"}' in go.base_file("apis")
    assert "clientOptionKeys" not in go.base_file("core")


def test_option_keys_of_apis_refuse_a_call_with_other_options() -> None:
    f = fn(options=[model.Option("apiKey", "string", default="")], kind="network")
    with pytest.raises(SystemExit, match=r"demo\.check declares"):
        go.option_keys(make_domain([f], "apis"))


def test_indent_nests_by_brace_and_paren_depth() -> None:
    lines = ["var (", "_ f = g", ")", "a {", "b", "}", "", "c("]
    assert go.indent(lines) == ["var (", "\t_ f = g", ")", "a {", "\tb", "}", "", "c("]


def test_go_value_quotes_a_string_and_braces_a_list() -> None:
    assert go.go_value("GO") == '"GO"'
    assert go.go_value(None) == '""'
    assert go.go_value(["DF", "GO"]) == '{"DF", "GO"}'
    assert go.go_value([]) == "{}"


def test_table_lines_of_a_key_table_use_a_string_or_a_list_element() -> None:
    names_table = model.KeyTable("demo.R2", {"a": "x"})
    assert go.table_lines("names", names_table) == [
        "// Data for demo.R2.",
        "var names = map[string]string{",
        '\t"a": "x",',
        "}",
        "",
    ]
    regions = model.KeyTable("demo.R1", {"1": ["DF", "GO"], "5": []})
    assert go.table_lines("regions", regions)[1] == "var regions = map[string][]string{"


def test_table_lines_of_a_row_table_declare_a_row_struct() -> None:
    rows = model.RowTable("demo.R3", ["uf", "code"], [["DF", "53"], ["GO", None]], large=False)
    lines = go.table_lines("districts", rows)
    assert lines[:3] == [
        "// districtsRow is one row of districts. An absent cell is empty.",
        "type districtsRow struct {",
        "\tuf, code string",
    ]
    assert '\t{"DF", "53"},' in lines
    assert '\t{"GO", ""},' in lines


def test_data_file_writes_each_table_of_the_domain() -> None:
    data: dict[str, object] = {
        "regions": {"rule": "demo.R1", "values": {"1": ["DF", "GO"], "5": []}},
        "names": {"rule": "demo.R2", "values": {"a": "x"}},
        "codes": {
            "rule": "demo.R3",
            "columns": ["code", "name", "source"],
            "rows": [["53", "Brasilia", "x"]],
        },
    }
    text = go.data_file(make_domain([], data=data))
    assert text.startswith("// ")
    assert "\npackage demo\n" in text
    assert 'var regions = map[string][]string{\n\t"1": {"DF", "GO"},\n\t"5": {},\n}' in text
    assert 'var names = map[string]string{\n\t"a": "x",\n}' in text
    assert "type codesRow struct {\n\tcode, name string\n}" in text
    assert '\t{"53", "Brasilia"},' in text


@pytest.mark.usefixtures("spec_root")
def test_core_area_files_import_their_domain_only() -> None:
    d = make_domain([check_fn()])
    registry = go.registry_file("core", d)
    assert f'\t"{CORE}/demo"\n' in registry
    assert '\t"maps"\n' in registry
    assert "context" not in registry
    pins = go.pins_file("core", d)
    assert f'\t"{CORE}/demo"\n' in pins
    assert "context" not in pins
    assert "apis" not in pins
    assert "var (\n\t_ func(string) bool = demo.Check\n" in pins


@pytest.mark.usefixtures("spec_root")
def test_apis_area_files_import_the_module_and_the_context() -> None:
    d = make_domain([fn(options=CLIENT, kind="network", returns="bool")], "apis")
    registry = go.registry_file("apis", d)
    assert '\t"context"\n' in registry
    assert "demo.Check(context.Background(), v0, opts...)" in registry
    pins = go.pins_file("apis", d)
    assert f'\tapis "{APIS}"\n' in pins
    assert '\t"context"\n' in pins


@pytest.mark.usefixtures("spec_root")
def test_apis_pins_without_options_do_not_import_the_module() -> None:
    d = make_domain([fn(kind="network")], "apis")
    assert 'apis "' not in go.pins_file("apis", d)


@pytest.mark.usefixtures("spec_root")
def test_render_writes_one_registry_and_pins_file_per_domain_and_a_base_with_no_domain() -> None:
    data: dict[str, object] = {"names": {"rule": "demo.R2", "values": {"a": "x"}}}
    with_data = make_domain([check_fn()], data=data)
    plain = make_domain([check_fn()], domain_id="plain")
    net = make_domain([fn(kind="network", options=CLIENT)], "apis", domain_id="net")
    files = go.render([with_data, plain, net])
    core = "packages/go/brasilinterface/internal/eval"
    apis = "packages/go/brasilinterface-apis/internal/eval"
    assert set(files) == {
        f"{core}/generated.go",
        f"{core}/demo_registry.go",
        f"{core}/demo_pins.go",
        f"{core}/plain_registry.go",
        f"{core}/plain_pins.go",
        f"{apis}/generated.go",
        f"{apis}/net_registry.go",
        f"{apis}/net_pins.go",
        "packages/go/brasilinterface/demo/data_generated.go",
    }
    assert f'\t"{CORE}/plain"\n' in files[f"{core}/plain_registry.go"]
    assert "var (\n\t_ func(string) bool = plain.Check\n" in files[f"{core}/plain_pins.go"]
    base = files[f"{core}/generated.go"]
    assert "demo" not in base
    assert "plain" not in base


def test_import_block_with_standard_packages_only_has_no_blank_line() -> None:
    assert go.import_block(["maps"], []) == ["import (", '\t"maps"', ")"]
