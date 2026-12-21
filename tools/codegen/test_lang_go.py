"""Tests for the Go backend's branches the real spec never reaches (tools/codegen/langs/go.py)."""

import json
from dataclasses import replace
from pathlib import Path

import pytest

from tools.codegen import model
from tools.codegen.langs import go

SPEC_CORE = "example.com/brasil/packages/go/brasilinterface"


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


def make_domain(
    functions: list[model.Function],
    data: dict[str, model.DataTable] | None = None,
) -> model.Domain:
    """Return the demo domain with the given functions and, when given, its data tables."""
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


@pytest.fixture
def spec_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Return a spec tree whose naming.json names the Go core module, so core_path reads it."""
    (tmp_path / "spec/conventions").mkdir(parents=True)
    naming = {"languages": {"go": {"package": {"core": SPEC_CORE}}}}
    (tmp_path / "spec/conventions/naming.json").write_text(json.dumps(naming))
    monkeypatch.setattr(model, "ROOT", tmp_path)
    return tmp_path


@pytest.mark.usefixtures("spec_root")
def test_core_path_is_the_module_named_in_naming_json() -> None:
    assert go.core_path() == SPEC_CORE


def test_fallible_is_false_for_a_plain_predicate() -> None:
    assert not go.fallible(check_fn())


def test_fallible_is_true_for_a_predicate_with_two_arguments() -> None:
    two = replace(check_fn(), params=[{"name": "a", "type": "string"}, {"name": "b", "type": "string"}])
    assert go.fallible(two)


def test_fallible_is_false_for_an_enum_option() -> None:
    fn = replace(check_fn(), options=[model.Option("mode", "enum<a,b>", "a")])
    assert not go.fallible(fn)


def test_fallible_is_true_for_a_free_form_option() -> None:
    fn = replace(check_fn(), options=[model.Option("uf", "string", "")])
    assert go.fallible(fn)


def test_fallible_is_false_for_a_bool_option() -> None:
    fn = replace(check_fn(), options=[model.Option("strict", "bool", default=False)])
    assert not go.fallible(fn)


def test_fallible_follows_the_errors_of_a_lookup() -> None:
    with_errors = replace(check_fn(), kind="lookup", returns="record<DemoInfo>", errors=["demo.E1"])
    without = replace(check_fn(), kind="lookup", returns="record<DemoInfo>")
    assert go.fallible(with_errors)
    assert not go.fallible(without)


def test_result_type_drops_the_domain_prefix_of_a_record() -> None:
    fn = replace(check_fn(), kind="lookup", returns="record<DemoInfo>")
    assert go.result_type(make_domain([fn]), fn) == "demo.Info"


def test_result_type_wraps_an_error_when_the_call_can_fail() -> None:
    fn = replace(check_fn(), kind="generate", returns="string", errors=["demo.E1"])
    assert go.result_type(make_domain([fn]), fn) == "(string, error)"


def test_result_type_rejects_a_type_with_no_go_form() -> None:
    fn = replace(check_fn(), returns="blob")
    with pytest.raises(SystemExit, match="no Go type for blob in demo"):
        go.result_type(make_domain([fn]), fn)


def test_param_type_maps_a_scalar_and_rejects_anything_else() -> None:
    assert go.param_type({"name": "value", "type": "string"}) == "string"
    with pytest.raises(SystemExit, match="no Go type for blob"):
        go.param_type({"name": "value", "type": "blob"})


def test_pin_adds_the_options_variadic_and_the_error_result() -> None:
    fn = replace(
        check_fn(),
        options=[model.Option("obfuscate", "bool", default=False)],
        kind="generate",
        returns="string",
        errors=["demo.E1"],
    )
    assert go.pin(make_domain([fn]), fn) == ("func(string, ...demo.CheckOption) (string, error)", "demo.Check")


def test_option_call_reads_a_bool_with_its_with_function() -> None:
    call = go.option_call(make_domain([]), model.Option("strict", "bool", default=False))
    assert call == ['boolOpts(o, "strict", demo.WithStrict)']


def test_option_call_maps_an_enum_one_entry_per_line_and_aligns_them() -> None:
    call = go.option_call(make_domain([]), model.Option("mode", "enum<permissive,strict>", "permissive"))
    assert call == [
        'enumOpts(o, "mode", map[string]demo.Mode{',
        '"permissive": demo.ModePermissive,',
        '"strict":     demo.ModeStrict,',
        "}, demo.WithMode)",
    ]


def test_option_call_rejects_a_type_with_no_mapping() -> None:
    with pytest.raises(SystemExit, match="no option mapping for int"):
        go.option_call(make_domain([]), model.Option("count", "int", 1))


def test_option_lines_declare_opts_then_check_the_error() -> None:
    lines = go.option_lines(make_domain([]), model.Option("strict", "bool", default=False))
    assert lines == [
        'opts, err := boolOpts(o, "strict", demo.WithStrict)',
        "if err != nil {",
        "return nil, err",
        "}",
    ]


def test_adapter_without_arguments_or_options_ignores_both() -> None:
    fn = replace(check_fn(), params=[])
    assert go.adapter(make_domain([fn]), fn) == [
        '"demo.check": func(_ []any, _ map[string]any) (any, error) {',
        "return demo.Check(), nil",
        "},",
    ]


def test_adapter_reads_one_argument_and_one_option_into_a_fallible_call() -> None:
    fn = replace(
        check_fn(),
        options=[model.Option("strict", "bool", default=False)],
        kind="generate",
        returns="string",
        errors=["demo.E1"],
    )
    assert go.adapter(make_domain([fn]), fn) == [
        '"demo.check": func(a []any, o map[string]any) (any, error) {',
        "v0, err := argString(a)",
        "if err != nil {",
        "return nil, err",
        "}",
        'opts, err := boolOpts(o, "strict", demo.WithStrict)',
        "if err != nil {",
        "return nil, err",
        "}",
        "return demo.Check(v0, opts...)",
        "},",
    ]


def test_adapter_rejects_more_than_one_argument() -> None:
    fn = replace(check_fn(), params=[{"name": "a", "type": "string"}, {"name": "b", "type": "string"}])
    with pytest.raises(SystemExit, match=r"demo\.check needs more than one argument or option"):
        go.adapter(make_domain([fn]), fn)


def test_adapter_rejects_more_than_one_option() -> None:
    fn = replace(
        check_fn(),
        options=[model.Option("a", "bool", default=False), model.Option("b", "bool", default=False)],
    )
    with pytest.raises(SystemExit, match=r"demo\.check needs more than one argument or option"):
        go.adapter(make_domain([fn]), fn)


def test_indent_nests_by_brace_and_paren_depth() -> None:
    lines = ["var (", "_ f = g", ")", "a {", "b", "}", "", "c("]
    assert go.indent(lines) == ["var (", "\t_ f = g", ")", "a {", "\tb", "}", "", "c("]


def test_go_value_quotes_a_string_and_braces_a_list() -> None:
    assert go.go_value("GO") == '"GO"'
    assert go.go_value(["DF", "GO"]) == '{"DF", "GO"}'
    assert go.go_value([]) == "{}"


def test_data_file_writes_each_table_as_an_unexported_map() -> None:
    data: dict[str, model.DataTable] = {
        "regions": {"rule": "demo.R1", "values": {"1": ["DF", "GO"], "5": []}},
        "names": {"rule": "demo.R2", "values": {"a": "x"}},
    }
    expected = [
        f"// {model.HEADER}",
        "",
        "package demo",
        "",
        "// Data for demo.R1.",
        "var regions = map[string][]string{",
        '\t"1": {"DF", "GO"},',
        '\t"5": {},',
        "}",
        "",
        "// Data for demo.R2.",
        "var names = map[string]string{",
        '\t"a": "x",',
        "}",
        "",
    ]
    assert go.data_file(make_domain([]), data) == "\n".join(expected[:-1]) + "\n"


@pytest.mark.usefixtures("spec_root")
def test_render_writes_the_registry_pins_and_only_the_domains_with_data() -> None:
    data: dict[str, model.DataTable] = {"names": {"rule": "demo.R2", "values": {"a": "x"}}}
    with_data = make_domain([check_fn()], data)
    without = model.Domain("plain", make_domain([]).contract, [check_fn()], {})
    files = go.render([with_data, without])
    assert set(files) == {go.OUT, f"{go.UNIT}/demo/data_generated.go"}
    text = files[go.OUT]
    assert text.startswith(f"// {model.HEADER}\n\npackage eval\n\nimport (\n")
    assert f'\t"{SPEC_CORE}/demo"\n' in text
    assert f'\t"{SPEC_CORE}/plain"\n' in text
    assert '\t"demo.check": func(a []any, _ map[string]any) (any, error) {' in text
    assert "var (\n\t_ func(string) bool = demo.Check\n" in text
