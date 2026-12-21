"""Tests for the Dart backend: the layout rules and the branches the real spec never reaches."""

import pytest

from tools.codegen import model
from tools.codegen.langs import dart


def make_fn(
    op: str = "check",
    kind: str = "predicate",
    params: list[model.Param] | None = None,
    options: list[model.Option] | None = None,
    returns: str = "bool",
) -> model.Function:
    """Return a function with one string parameter unless params is given."""
    return model.Function(
        id=f"demo.{op}",
        domain="demo",
        op=op,
        kind=kind,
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
    functions: list[model.Function],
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
    return model.Domain("demo", contract, functions, types or {})


def strings(n: int) -> list[model.Param]:
    """Return n string parameters named p0 to p(n-1)."""
    return [{"name": f"p{i}", "type": "string"} for i in range(n)]


def test_dart_type_rejects_an_unknown_type() -> None:
    with pytest.raises(SystemExit, match="no Dart type for blob in demo"):
        dart.dart_type("blob", make_domain([]))


def test_dart_type_names_a_record_in_its_domain_library() -> None:
    assert dart.dart_type("record<Info>", make_domain([])) == "demo.Info"


def test_option_type_rejects_a_type_with_no_dart_form() -> None:
    with pytest.raises(SystemExit, match="no option type for int"):
        dart.option_type(make_domain([]), model.Option("count", "int", 1))


def test_option_arg_reads_a_bool_option_with_its_default() -> None:
    assert dart.option_arg(make_domain([]), model.Option("obfuscate", "bool", default=False)) == (
        "(o['obfuscate'] ?? false) as bool"
    )


def test_option_arg_reads_an_enum_option_by_name() -> None:
    opt = model.Option("mode", "enum<permissive,strict>", "permissive")
    assert dart.option_arg(make_domain([]), opt) == ("demo.Mode.values.byName((o['mode'] ?? 'permissive') as String)")


def test_arguments_lists_the_parameters_then_the_named_options() -> None:
    fn = make_fn(params=strings(2), options=[model.Option("obfuscate", "bool", default=False)])
    assert dart.arguments(make_domain([]), fn) == [
        "a[0]! as String",
        "a[1]! as String",
        "obfuscate: (o['obfuscate'] ?? false) as bool",
    ]


def test_fit_rejects_a_line_wider_than_dart_format_allows() -> None:
    assert dart.fit(["x" * 80]) == ["x" * 80]
    with pytest.raises(SystemExit, match="line over 80 columns"):
        dart.fit(["x" * 81])


def test_record_helper_keeps_a_short_helper_on_one_line() -> None:
    domain = make_domain([], {"Info": {"uf": "string"}})
    assert dart.record_helper(domain, "Info") == [
        "Map<String, Object?> _jsonInfo(demo.Info r) => {'uf': r.uf};",
    ]


def test_record_helper_wraps_a_long_helper_one_field_per_line() -> None:
    fields = {f"field{i}": "string" for i in range(8)}
    lines = dart.record_helper(make_domain([], {"Info": fields}), "Info")
    assert lines[0] == "Map<String, Object?> _jsonInfo(demo.Info r) => {"
    assert lines[1] == "  'field0': r.field0,"
    assert lines[-1] == "};"


def test_registry_entry_puts_a_short_call_on_one_line() -> None:
    assert dart.registry_entry(make_domain([]), make_fn()) == [
        "  'demo.check': (a, o) => demo.check(a[0]! as String),",
    ]


def test_registry_entry_moves_a_long_call_after_the_arrow() -> None:
    lines = dart.registry_entry(make_domain([]), make_fn(op="checkSomethingLonger"))
    assert lines == [
        "  'demo.checkSomethingLonger': (a, o) =>",
        "      demo.checkSomethingLonger(a[0]! as String),",
    ]


def test_registry_entry_puts_each_argument_on_its_own_line_when_it_must() -> None:
    lines = dart.registry_entry(make_domain([]), make_fn(params=strings(8)))
    assert lines[0] == "  'demo.check': (a, o) => demo.check("
    assert lines[1] == "    a[0]! as String,"
    assert lines[-1] == "  ),"


def test_registry_entry_wraps_a_record_result_in_its_json_helper() -> None:
    fn = make_fn(returns="record<Info>")
    assert dart.registry_entry(make_domain([]), fn) == [
        "  'demo.check': (a, o) => _jsonInfo(demo.check(a[0]! as String)),",
    ]


def test_registry_entry_rejects_a_record_call_too_long_to_lay_out() -> None:
    fn = make_fn(params=strings(8), returns="record<Info>")
    with pytest.raises(SystemExit, match=r"record call too long to lay out: demo\.check"):
        dart.registry_entry(make_domain([]), fn)


def test_registry_entry_rejects_a_return_type_with_no_dart_form() -> None:
    with pytest.raises(SystemExit, match="no Dart type for float in demo"):
        dart.registry_entry(make_domain([]), make_fn(returns="float"))


def test_registry_lists_the_record_helpers_and_every_entry() -> None:
    domain = make_domain([make_fn(returns="record<Info>")], {"Info": {"uf": "string"}})
    text = dart.registry([domain])
    assert "import 'package:brasil_interface/demo.dart' as demo;" in text
    assert "Map<String, Object?> _jsonInfo(demo.Info r) => {'uf': r.uf};" in text
    assert "  'demo.check': (a, o) => _jsonInfo(demo.check(a[0]! as String))," in text


def test_pin_declares_a_typedef_and_a_const_tear_off() -> None:
    assert dart.pin(make_domain([]), make_fn()) == [
        "typedef PinDemoCheck = bool Function(String value);",
        "const PinDemoCheck pinDemoCheck = demo.check;",
    ]


def test_pin_adds_the_named_options_to_the_signature() -> None:
    fn = make_fn(options=[model.Option("obfuscate", "bool", default=False)])
    assert dart.pin(make_domain([]), fn)[0] == ("typedef PinDemoCheck = bool Function(String value, {bool obfuscate});")


def test_data_literal_quotes_a_string_and_lists_a_list() -> None:
    assert dart.data_literal("RS") == "'RS'"
    assert dart.data_literal(["DF", "GO"]) == "['DF', 'GO']"


def test_data_type_is_string_or_list_and_rejects_a_mix() -> None:
    assert dart.data_type({"1": "x", "2": "y"}) == "String"
    assert dart.data_type({"1": ["x"], "2": []}) == "List<String>"
    with pytest.raises(SystemExit, match="a data table mixes strings and lists"):
        dart.data_type({"1": "x", "2": ["y"]})


def test_data_tables_is_none_without_a_table() -> None:
    assert dart.data_tables(make_domain([])) is None
    assert dart.data_tables(make_domain([], data={})) is None


def test_data_tables_writes_each_table_as_a_const_map() -> None:
    table: model.DataTable = {"rule": "demo.R1", "values": {"1": "x"}}
    text = dart.data_tables(make_domain([], data={"codes": table}))
    assert text is not None
    assert "const Map<String, String> demoCodes = {" in text
    assert "  '1': 'x'," in text


def test_pins_writes_one_const_per_function_under_the_header() -> None:
    text = dart.pins([make_domain([make_fn()])])
    assert text.startswith(f"// {model.HEADER}\n")
    assert "const PinDemoCheck pinDemoCheck = demo.check;" in text


def test_render_writes_the_data_file_only_for_a_domain_with_tables() -> None:
    table: model.DataTable = {"rule": "demo.R1", "values": {"1": "x"}}
    with_data = dart.render([make_domain([make_fn()], data={"codes": table})])
    assert set(with_data) == {
        "packages/dart/lib/src/generated/registry.dart",
        "packages/dart/bin/generated/pins.dart",
        "packages/dart/lib/src/generated/demo_data.dart",
    }
    without = dart.render([make_domain([make_fn()])])
    assert set(without) == {
        "packages/dart/lib/src/generated/registry.dart",
        "packages/dart/bin/generated/pins.dart",
    }
