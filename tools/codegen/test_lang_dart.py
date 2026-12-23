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
    *,
    name: str = "demo",
    network: bool = False,
) -> model.Domain:
    """Return a domain with the given functions, record types and data tables."""
    kind = "network" if network else "predicate"
    function = model.ContractFunction(kind=kind, summary={}, params=[], returns={}, rules=[], errors=[])
    contract: model.Contract = {
        "title": {"en": "Demo"},
        "summary": {"en": "Demo."},
        "rules": [],
        "functions": {"check": function},
        "cases": [],
    }
    if data is not None:
        contract["data"] = data
    return model.Domain(name, contract, functions, types or {})


def strings(n: int) -> list[model.Param]:
    """Return n string parameters named p0 to p(n-1)."""
    return [{"name": f"p{i}", "type": "string"} for i in range(n)]


CORE = dart.PACKAGES["core"]
APIS = dart.PACKAGES["apis"]


def test_alias_is_the_snake_case_domain_name() -> None:
    assert dart.alias(make_domain([], name="pixCode")) == "pix_code"


def test_dart_type_maps_the_scalars() -> None:
    d = make_domain([])
    assert dart.dart_type(d, "string") == "String"
    assert dart.dart_type(d, "decimal") == "String"
    assert dart.dart_type(d, "int") == "int"


def test_dart_type_wraps_lists_and_optionals() -> None:
    d = make_domain([], {"Info": {"uf": "string"}})
    assert dart.dart_type(d, "list<string>") == "List<String>"
    assert dart.dart_type(d, "list<record<Info>>") == "List<demo.Info>"
    assert dart.dart_type(d, "optional<string>") == "String?"
    assert dart.dart_type(d, "optional<record<Info>>") == "demo.Info?"


def test_dart_type_names_a_record_in_its_domain_library() -> None:
    assert dart.dart_type(make_domain([]), "record<Info>") == "demo.Info"


def test_dart_type_rejects_an_unknown_type() -> None:
    with pytest.raises(SystemExit, match="no Dart type for float in demo"):
        dart.dart_type(make_domain([]), "float")
    with pytest.raises(SystemExit, match="no Dart type for float in demo"):
        dart.dart_type(make_domain([]), "optional<float>")


def test_option_type_names_an_enum_by_its_domain_library() -> None:
    opt = model.Option("mode", "enum<permissive,strict>", "permissive")
    assert dart.option_type(make_domain([]), opt) == "demo.Mode"


def test_option_type_maps_a_bool_a_time_and_the_rest() -> None:
    d = make_domain([])
    assert dart.option_type(d, model.Option("obfuscate", "bool", default=False)) == "bool"
    assert dart.option_type(d, model.Option("timeout", "int", default=10)) == "Duration"
    assert dart.option_type(d, model.Option("uf", "uf", None)) == "String?"


def test_fit_keeps_a_line_on_one_row_when_it_fits() -> None:
    assert dart.fit("x = f(", ["a", "b"], ");") == ["x = f(a, b);"]


def test_fit_puts_each_item_on_its_own_line_when_too_wide() -> None:
    items = ["a" * 40, "b" * 40]
    assert dart.fit("  head(", items, ");") == [
        "  head(",
        f"    {items[0]},",
        f"    {items[1]},",
        "  );",
    ]


def test_option_lines_check_an_enum_against_its_choices_then_read_it() -> None:
    d = make_domain([])
    opt = model.Option("mode", "enum<permissive,strict>", "permissive")
    rule: model.ContractOption = {"name": "mode", "type": opt.type, "default": "permissive", "rule": "demo.R7"}
    d.contract["functions"]["check"]["options"] = [rule]
    assert dart.option_lines(d, make_fn(options=[opt]), opt) == [
        "final modeName = o.read('mode', 'permissive');",
        "if (!demo.Mode.values.any((v) => v.name == modeName)) {",
        "  throw badArgument(",
        "    'demo.check',",
        "    'mode',",
        "    'demo.R7',",
        "    'mode is not permissive or strict',",
        "  );",
        "}",
        "final mode = demo.Mode.values.byName(modeName);",
    ]


def test_option_lines_read_a_bool_with_its_default() -> None:
    opt = model.Option("obfuscate", "bool", default=False)
    lines = dart.option_lines(make_domain([]), make_fn(options=[opt]), opt)
    assert lines == ["final obfuscate = o.read('obfuscate', false);"]


def test_option_lines_read_a_time_in_seconds_as_a_duration() -> None:
    opt = model.Option("timeout", "int", default=10)
    lines = dart.option_lines(make_domain([]), make_fn(options=[opt]), opt)
    assert lines == ["final timeout = Duration(seconds: o.read('timeout', 10));"]


def test_option_lines_read_any_other_option_as_a_nullable_string() -> None:
    opt = model.Option("baseUrl", "string", "https://x")
    lines = dart.option_lines(make_domain([]), make_fn(options=[opt]), opt)
    assert lines == ["final baseUrl = o.read<String?>('baseUrl', null);"]


def test_argument_lines_read_a_text_through_the_shared_reader() -> None:
    assert dart.argument_lines("demo.check", {"name": "value", "type": "string"}, 1) == [
        "final arg1 = readText(a, 1, 'demo.check', 'value');"
    ]
    long = dart.argument_lines("phone.removeInternationalDialingCode", {"name": "value", "type": "string"}, 0)
    assert long == [
        "final arg0 = readText(",
        "  a,",
        "  0,",
        "  'phone.removeInternationalDialingCode',",
        "  'value',",
        ");",
    ]


def test_argument_lines_read_a_record_through_its_helper() -> None:
    assert dart.argument_lines("demo.check", {"name": "fields", "type": "record<Info>"}, 0) == [
        "final arg0 = _info(a[0]! as Map<String, Object?>, 'demo.check');"
    ]


def test_to_json_leaves_a_scalar_as_it_is() -> None:
    assert dart.to_json("string", "r.uf") == "r.uf"
    assert dart.to_json("list<string>", "r.items") == "r.items"
    assert dart.to_json("optional<string>", "r.uf") == "r.uf"


def test_to_json_maps_a_record_and_a_list_of_records() -> None:
    assert dart.to_json("record<Info>", "r") == "_jsonInfo(r)"
    assert dart.to_json("list<record<Info>>", "result") == ("[for (final r in result) _jsonInfo(r)]")


def test_to_json_maps_an_optional_record_and_null_safely() -> None:
    assert dart.to_json("optional<record<Info>>", "result") == ("result == null ? null : _jsonInfo(result)")


def test_registry_entry_is_one_line_for_a_call_with_no_arguments() -> None:
    fn = make_fn(params=[])
    assert dart.registry_entry(CORE, make_domain([]), fn) == [
        "  'demo.check': (a, o) => demo.check(),",
    ]


def test_registry_entry_is_a_block_when_an_argument_is_read() -> None:
    assert dart.registry_entry(CORE, make_domain([]), make_fn()) == [
        "  'demo.check': (a, o) {",
        "    if (a.isNotEmpty && a[0] is! String) return false;",
        "    final arg0 = readText(a, 0, 'demo.check', 'value');",
        "    return demo.check(arg0);",
        "  },",
    ]


def test_registry_entry_marks_an_apis_entry_async_and_awaits_the_call() -> None:
    assert dart.registry_entry(APIS, make_domain([]), make_fn()) == [
        "  'demo.check': (a, o) async {",
        "    if (a.isNotEmpty && a[0] is! String) return false;",
        "    final arg0 = readText(a, 0, 'demo.check', 'value');",
        "    return await demo.check(arg0);",
        "  },",
    ]


def test_registry_entry_wraps_a_long_call_one_argument_per_line() -> None:
    lines = dart.registry_entry(CORE, make_domain([]), make_fn(params=strings(20)))
    assert lines[0] == "  'demo.check': (a, o) {"
    assert "    return demo.check(" in lines
    assert lines[-2] == "    );"


def test_registry_entry_reads_a_format_text_argument_without_the_predicate_guard() -> None:
    assert dart.registry_entry(CORE, make_domain([]), make_fn(kind="format")) == [
        "  'demo.check': (a, o) {",
        "    final arg0 = readText(a, 0, 'demo.check', 'value');",
        "    return demo.check(arg0);",
        "  },",
    ]


def test_registry_entry_checks_a_predicate_options_before_its_value_type() -> None:
    fn = make_fn(options=[model.Option("obfuscate", "bool", default=False)])
    assert dart.registry_entry(CORE, make_domain([]), fn) == [
        "  'demo.check': (a, o) {",
        "    final obfuscate = o.read('obfuscate', false);",
        "    if (a.isNotEmpty && a[0] is! String) return false;",
        "    final arg0 = readText(a, 0, 'demo.check', 'value');",
        "    return demo.check(arg0, obfuscate: obfuscate);",
        "  },",
    ]


def test_registry_entry_reads_an_option_before_the_call() -> None:
    fn = make_fn(params=[], options=[model.Option("obfuscate", "bool", default=False)])
    assert dart.registry_entry(CORE, make_domain([]), fn) == [
        "  'demo.check': (a, o) {",
        "    final obfuscate = o.read('obfuscate', false);",
        "    return demo.check(obfuscate: obfuscate);",
        "  },",
    ]


def test_registry_entry_stores_a_record_result_then_converts_it() -> None:
    fn = make_fn(returns="record<Info>")
    assert dart.registry_entry(CORE, make_domain([]), fn) == [
        "  'demo.check': (a, o) {",
        "    if (a.isNotEmpty && a[0] is! String) return false;",
        "    final arg0 = readText(a, 0, 'demo.check', 'value');",
        "    final result = demo.check(arg0);",
        "    return _jsonInfo(result);",
        "  },",
    ]


def test_registry_entry_converts_an_optional_record_null_safely() -> None:
    fn = make_fn(params=[], returns="optional<record<Info>>")
    assert dart.registry_entry(CORE, make_domain([]), fn) == [
        "  'demo.check': (a, o) {",
        "    final result = demo.check();",
        "    return result == null ? null : _jsonInfo(result);",
        "  },",
    ]


def test_registry_entry_awaits_a_record_result_on_apis() -> None:
    fn = make_fn(returns="record<Info>")
    lines = dart.registry_entry(APIS, make_domain([]), fn)
    assert "    final result = await demo.check(arg0);" in lines


def test_json_helper_keeps_a_short_record_on_one_line() -> None:
    domain = make_domain([], {"Info": {"uf": "string"}})
    assert dart.json_helper(domain, "Info") == [
        "Map<String, Object?> _jsonInfo(demo.Info r) => {'uf': r.uf};",
    ]


def test_json_helper_wraps_a_long_record_one_field_per_line() -> None:
    fields = {f"field{i}": "string" for i in range(8)}
    lines = dart.json_helper(make_domain([], {"Info": fields}), "Info")
    assert lines[0] == "Map<String, Object?> _jsonInfo(demo.Info r) => {"
    assert lines[1] == "  'field0': r.field0,"
    assert lines[-1] == "};"


def test_json_helper_moves_the_map_after_the_arrow_when_only_the_brace_is_too_wide() -> None:
    record = "A" * 21  # the head up to `=>` is 80 columns, the brace makes it 82
    lines = dart.json_helper(make_domain([], {record: {"uf": "string"}}), record)
    assert lines == [f"Map<String, Object?> _json{record}(demo.{record} r) =>", "    {'uf': r.uf};"]


def test_json_helper_puts_a_parameter_of_a_long_head_on_its_own_line() -> None:
    record = "AVeryLongRecordNameForTheHelperHead"
    domain = make_domain([], {record: {"uf": "string"}})
    assert dart.json_helper(domain, record) == [
        f"Map<String, Object?> _json{record}(",
        f"  demo.{record} r,",
        ") => {'uf': r.uf};",
    ]


def test_fit_wraps_at_the_width_it_is_given() -> None:
    assert dart.fit("x = f(", ["a", "b"], ");", width=8) == ["x = f(", "  a,", "  b,", ");"]


def test_record_helper_checks_each_key_and_keeps_a_short_helper_on_one_line() -> None:
    domain = make_domain([], {"Info": {"uf": "optional<string>"}})
    assert dart.record_helper(domain, "Info") == [
        "demo.Info _info(Map<String, Object?> r, String fn) {",
        "  const keys = ['uf'];",
        "  for (final key in r.keys) {",
        "    if (!keys.contains(key)) {",
        "      throw badArgument(fn, key, 'C-OPT-1', 'unknown field $key');",
        "    }",
        "  }",
        "  return demo.Info(uf: r['uf'] as String?);",
        "}",
        "",
    ]


def test_record_helper_wraps_a_long_helper_one_field_per_line() -> None:
    fields = {f"field{i}": "string" for i in range(8)}
    lines = dart.record_helper(make_domain([], {"Info": fields}), "Info")
    assert lines[1] == "  const keys = ["
    assert lines[2] == "    'field0',"
    assert "  return demo.Info(" in lines
    assert lines[lines.index("  return demo.Info(") + 1] == "    field0: r['field0']! as String,"
    assert lines[-3:] == ["  );", "}", ""]


def test_imports_lists_each_domain_library_sorted() -> None:
    domains = [make_domain([], name="pixCode"), make_domain([], name="cpf")]
    assert dart.imports(CORE, domains) == [
        "import 'package:brasil_interface/cpf.dart' as cpf;",
        "import 'package:brasil_interface/pix_code.dart' as pix_code;",
    ]


def test_registry_area_lists_the_record_helpers_and_every_entry() -> None:
    fn = make_fn(params=[{"name": "n", "type": "int"}], returns="record<Info>")
    text = dart.registry_area(CORE, make_domain([fn], {"Info": {"uf": "string"}}))
    assert text.startswith(f"// {model.HEADER}\n")
    assert "import 'package:brasil_interface/demo.dart' as demo;" in text
    assert "import 'package:brasil_interface/src/errors.dart';" not in text
    assert "import 'package:brasil_interface/src/generated/registry.dart';" in text
    assert "Map<String, Object?> _jsonInfo(demo.Info r) => {'uf': r.uf};" in text
    assert "const Map<String, List<String>> demoDeclared = {" in text
    assert "final Map<String, Entry> demoEntries = {" in text
    assert "  'demo.check': (a, o) {" in text


def test_registry_area_adds_an_argument_record_helper_when_one_is_read() -> None:
    fn = make_fn(params=[{"name": "fields", "type": "record<Info>"}])
    text = dart.registry_area(CORE, make_domain([fn], {"Info": {"uf": "string"}}))
    assert "final arg0 = _info(a[0]! as Map<String, Object?>, 'demo.check');" in text


def test_registry_area_imports_the_errors_only_when_a_record_reader_or_option_check_throws() -> None:
    int_only = make_fn(params=[{"name": "n", "type": "int"}])
    assert "src/errors.dart" not in dart.registry_area(CORE, make_domain([int_only]))
    assert "src/errors.dart" not in dart.registry_area(CORE, make_domain([make_fn()]))


def test_registry_index_holds_the_one_text_reader_when_an_area_reads_text() -> None:
    reader = "String readText(List<Object?> a, int i, String fn, String field) {"
    assert reader in dart.registry(CORE, [make_domain([make_fn()])])
    assert reader not in dart.registry(CORE, [make_domain([make_fn(params=[{"name": "n", "type": "int"}])])])


def test_registry_index_joins_the_declared_options_and_entries_of_each_area() -> None:
    text = dart.registry(CORE, [make_domain([make_fn()]), make_domain([make_fn("alpha")], name="other")])
    assert "= {...demoDeclared, ...otherDeclared};" in text
    assert "= {...demoEntries, ...otherEntries};" in text
    assert "import 'package:brasil_interface/src/generated/registry/demo.dart';" in text
    assert "T read<T>(String key, T fallback) {" in text


def test_two_domains_give_two_area_files_and_one_index_line_each() -> None:
    files = dart.render([make_domain([make_fn()]), make_domain([make_fn("alpha")], name="other")])
    index = files["packages/dart/lib/src/generated/registry.dart"]
    assert "packages/dart/lib/src/generated/registry/demo.dart" in files
    assert "packages/dart/lib/src/generated/registry/other.dart" in files
    assert "packages/dart/bin/generated/pins/other.dart" in files
    assert index.count("...demoEntries") == 1
    assert index.count("...otherEntries") == 1


def test_registry_index_async_typedef_returns_a_future() -> None:
    text = dart.registry(APIS, [make_domain([make_fn()])])
    assert "typedef Entry = Future<Object?> Function(" in text


def test_literal_quotes_a_string_and_lists_a_list() -> None:
    assert dart.literal("RS") == "'RS'"
    assert dart.literal(["DF", "GO"]) == "['DF', 'GO']"


def test_literal_uses_double_quotes_for_a_string_with_an_apostrophe() -> None:
    assert dart.literal("Pau D'Arco") == '"Pau D\'Arco"'


def test_literal_writes_null_and_a_list() -> None:
    assert dart.literal(None) == "null"
    assert dart.literal(["x", "y"]) == "['x', 'y']"


def test_table_lines_write_a_key_table_as_a_string_map() -> None:
    table = model.KeyTable("demo.R1", {"1": "x"})
    text = dart.table_lines(make_domain([]), "codes", table)
    assert text == [
        "/// demo data `codes` (rule demo.R1).",
        "const Map<String, String> demoCodes = {",
        "  '1': 'x',",
        "};",
        "",
    ]


def test_table_lines_write_a_key_table_of_lists_as_a_list_map() -> None:
    table = model.KeyTable("demo.R1", {"1": ["DF", "GO"], "2": []})
    text = dart.table_lines(make_domain([]), "regions", table)
    assert "const Map<String, List<String>> demoRegions = {" in text


def test_table_lines_write_a_row_table_as_a_list_of_records() -> None:
    table = model.RowTable("demo.R1", ["code", "name"], [["1", "x"]], large=False)
    text = dart.table_lines(make_domain([]), "codes", table)
    assert "/// Columns: code, name." in text
    assert "const List<(String, String)> demoCodes = [" in text
    assert "  ('1', 'x')," in text


def test_table_lines_make_a_cell_nullable_when_a_row_has_none() -> None:
    rows: list[list[str | None]] = [["1", None], ["2", "y"]]
    table = model.RowTable("demo.R1", ["code", "name"], rows, large=False)
    text = dart.table_lines(make_domain([]), "codes", table)
    assert "const List<(String, String?)> demoCodes = [" in text


def test_table_lines_wrap_a_long_row_one_cell_per_line() -> None:
    row: list[str | None] = ["1" * 30, "2" * 30, "3" * 30]
    table = model.RowTable("demo.R1", ["a", "b", "c"], [row], large=False)
    text = dart.table_lines(make_domain([]), "codes", table)
    assert "  (" in text
    assert f"    '{row[0]}'," in text
    assert "  )," in text


def test_render_writes_both_packages_and_a_data_file_for_a_core_domain_with_tables() -> None:
    table: model.DataTable = {"rule": "demo.R1", "values": {"1": "x"}}
    files = dart.render([make_domain([make_fn()], data={"codes": table})])
    assert set(files) == {
        "packages/dart/lib/src/generated/registry.dart",
        "packages/dart/lib/src/generated/registry/demo.dart",
        "packages/dart/bin/generated/pins/demo.dart",
        "packages/dart/apis/lib/src/generated/registry.dart",
        "packages/dart/lib/src/generated/demo_data.dart",
    }
    assert "const Map<String, String> demoCodes = {" in files["packages/dart/lib/src/generated/demo_data.dart"]


def test_render_writes_the_apis_registry_for_a_network_domain() -> None:
    files = dart.render([make_domain([make_fn()], network=True)])
    assert "'demo.check': (a, o) async {" in files["packages/dart/apis/lib/src/generated/registry/demo.dart"]
    assert not any(path.endswith("demo_data.dart") for path in files)


def test_render_writes_no_data_file_without_tables() -> None:
    files = dart.render([make_domain([make_fn()])])
    assert not any(path.endswith("_data.dart") for path in files)
    assert len(files) == 4


def test_declared_lists_the_option_names_sorted_on_one_row() -> None:
    fn = make_fn(
        op="build",
        options=[
            model.Option(name="mode", type="bool", default=False),
            model.Option(name="amount", type="bool", default=False),
        ],
    )
    text = "\n".join(dart.declared_area(make_domain([fn])))
    assert "  'demo.build': ['amount', 'mode']," in text


def test_declared_breaks_a_long_row_one_name_per_line() -> None:
    options = [model.Option(name=f"option{i}WithALongName", type="bool", default=False) for i in range(5)]
    fn = make_fn(op="build", options=options)
    text = "\n".join(dart.declared_area(make_domain([fn])))
    assert "  'demo.build': [\n    'option0WithALongName',\n" in text
    assert "    'option4WithALongName',\n  ],\n" in text


def test_declared_keeps_one_entry_on_the_map_line_only_without_names() -> None:
    bare = "\n".join(dart.declared_area(make_domain([make_fn(op="isValid")])))
    assert "demoDeclared = {'demo.isValid': []};" in bare
    named = make_fn(op="isValid", options=[model.Option(name="mode", type="bool", default=False)])
    text = "\n".join(dart.declared_area(make_domain([named])))
    assert "demoDeclared = {\n  'demo.isValid': ['mode'],\n};" in text
    long = "\n".join(dart.declared_area(make_domain([make_fn(op="x" * 60)])))
    assert f"demoDeclared = {{\n  'demo.{'x' * 60}': [],\n}};" in long


def test_an_option_with_no_rule_in_its_contract_is_refused_by_name() -> None:
    option = model.Option("mode", "enum<a,b>", "a")
    with pytest.raises(ValueError, match="option mode has no rule in its contract"):
        dart.option_rule(make_domain([]), make_fn(options=[option]), option)
