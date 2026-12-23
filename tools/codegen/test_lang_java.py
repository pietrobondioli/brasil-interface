"""Tests for the Java backend: every branch of langs/java.py, and the exact text it writes."""

import json
from dataclasses import replace
from pathlib import Path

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
    """Return function demo.<op>; one string parameter unless `params` is given."""
    return model.Function(
        id=f"demo.{op}",
        domain="demo",
        op=op,
        kind=kind,
        params=[{"name": "value", "type": "string"}] if params is None else params,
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
    types: dict[str, dict[str, str]] | None = None,
    *,
    network: bool = False,
) -> model.Domain:
    """Return domain demo with the given functions, data and record types. `network` makes it an apis domain."""
    contract: model.Contract = {
        "title": {"en": "Demo"},
        "summary": {"en": "Demo."},
        "rules": [],
        "functions": {
            "check": {
                "kind": "network" if network else "predicate",
                "summary": {"en": "Checks."},
                "params": [],
                "returns": {},
                "rules": [],
                "errors": [],
            },
        },
        "cases": [],
    }
    if data is not None:
        contract["data"] = data
    return model.Domain("demo", contract, functions or [], types or {})


INFO = {"uf": "uf", "codes": "list<string>", "note": "optional<string>"}


def test_java_type_maps_scalars_lists_optionals_and_records() -> None:
    d = make_domain(types={"Info": INFO})
    assert java.java_type(d, "string") == "String"
    assert java.java_type(d, "bool") == "Boolean"
    assert java.java_type(d, "int") == "Long"
    assert java.java_type(d, "decimal") == "String"
    assert java.java_type(d, "list<string>") == "List<String>"
    assert java.java_type(d, "optional<string>") == "Optional<String>"
    assert java.java_type(d, "record<Info>") == "Demo.Info"


def test_java_type_rejects_a_type_with_no_java_form() -> None:
    with pytest.raises(SystemExit, match="no Java type for martian in demo"):
        java.java_type(make_domain(), "martian")


def test_option_line_reads_an_enum_a_flag_and_a_string() -> None:
    enum = model.Option("mode", "enum<permissive,strict>", "permissive")
    assert java.option_line(enum, "demo.run") == [
        'Adapter.choice("demo.run", o, "mode", Mode.class).ifPresent(b::mode);'
    ]
    flag = model.Option("formatted", "bool", default=False)
    assert java.option_line(flag, "demo.run") == ['Adapter.flag("demo.run", o, "formatted").ifPresent(b::formatted);']
    text = model.Option("base_url", "string", None)
    assert java.option_line(text, "demo.run") == ['Adapter.string("demo.run", o, "base_url").ifPresent(b::baseUrl);']


def test_option_line_breaks_before_ifpresent_when_the_line_is_too_long() -> None:
    long = model.Option("plate_format", "enum<mercosul,legacy>", "mercosul")
    assert java.option_line(long, "licensePlate.generate") == [
        'Adapter.choice("licensePlate.generate", o, "plate_format", PlateFormat.class)',
        "    .ifPresent(b::plateFormat);",
    ]


def test_options_lines_read_a_core_builder_and_an_apis_client_options() -> None:
    opts = [model.Option("formatted", "bool", default=False)]
    core = make_domain()
    assert java.options_lines(core, make_fn(options=opts)) == [
        "var b = Demo.CheckOptions.builder();",
        'Adapter.flag("demo.check", o, "formatted").ifPresent(b::formatted);',
        "var options = b.build();",
    ]
    apis = make_domain(network=True)
    assert java.options_lines(apis, make_fn(options=opts)) == [
        "var b = CheckOptions.builder();",
        'b.clientOptions(Adapter.clientOptions("demo.check", o));',
        'Adapter.flag("demo.check", o, "formatted").ifPresent(b::formatted);',
        "var options = b.build();",
    ]
    client = [model.Option("timeout", "int", default=10)]
    assert java.options_lines(apis, make_fn(options=client)) == [
        'var options = Adapter.clientOptions("demo.check", o);'
    ]


def test_argument_reads_a_record_an_integer_a_uf_or_text() -> None:
    assert java.argument({"name": "info", "type": "record<Info>"}, 0, "demo.run") == 'info("demo.run", args, 0)'
    assert java.argument({"name": "n", "type": "int"}, 1, "demo.run") == "Adapter.number(args, 1)"
    assert java.argument({"name": "uf", "type": "string"}, 1, "demo.run") == "Adapter.uf(args, 1)"
    assert java.argument({"name": "value", "type": "string"}, 2, "demo.run") == "Adapter.text(args, 2)"


def test_option_line_reads_a_uf_through_its_own_reader() -> None:
    assert java.option_line(model.Option("uf", "uf", None), "demo.run") == ["Adapter.uf(o).ifPresent(b::uf);"]


def test_option_keys_table_lists_every_function_with_its_sorted_keys() -> None:
    opts = [model.Option("uf", "uf", None), model.Option("mode", "enum<permissive,strict>", None)]
    funcs = [(make_domain(), make_fn(options=opts)), (make_domain(), make_fn(op="other"))]
    assert java.option_keys(funcs)[:3] == [
        "  /** The option keys each function declares. The JSON boundary rejects any other (C-OPT-1). */",
        "  static final Map<String, Set<String>> OPTION_KEYS =",
        "      Map.ofEntries(",
    ]


def test_to_json_maps_each_shape_of_result() -> None:
    d = make_domain()
    assert java.to_json(d, "optional<record<Info>>", "v") == "Adapter.orNull(v.map(GeneratedDemo::infoJson))"
    assert java.to_json(d, "optional<string>", "v") == "Adapter.orNull(v)"
    assert java.to_json(d, "list<record<Info>>", "v") == "v.stream().map(GeneratedDemo::infoJson).toList()"
    assert java.to_json(d, "list<string>", "v") == "v"
    assert java.to_json(d, "record<Info>", "v") == "infoJson(v)"
    assert java.to_json(d, "string", "v") == "v"


def test_handler_passes_params_and_options_and_returns_the_call() -> None:
    opts = [model.Option("formatted", "bool", default=False)]
    fn = make_fn(options=opts)
    assert java.handler(make_domain(), fn) == [
        "  private static @Nullable Object demoCheck(List<?> args, Map<?, ?> o) {",
        "    var b = Demo.CheckOptions.builder();",
        '    Adapter.flag("demo.check", o, "formatted").ifPresent(b::formatted);',
        "    var options = b.build();",
        "    var value = Adapter.text(args, 0);",
        "    return Demo.check(value, options);",
        "  }",
        "",
    ]


def test_handler_without_arguments_wraps_a_list_result_in_a_variable() -> None:
    fn = make_fn(params=[], returns="list<record<Info>>")
    assert java.handler(make_domain(types={"Info": INFO}), fn) == [
        "  private static @Nullable Object demoCheck() {",
        "    var result = Demo.check();",
        "    return result.stream().map(GeneratedDemo::infoJson).toList();",
        "  }",
        "",
    ]


def test_arm_passes_only_the_arguments_a_function_has() -> None:
    d = make_domain()
    assert java.arm(d, make_fn()) == '      case "demo.check" -> demoCheck(args);'
    assert java.arm(d, make_fn(params=[])) == '      case "demo.check" -> demoCheck();'
    both = make_fn(options=[model.Option("formatted", "bool", default=False)])
    assert java.arm(d, both) == '      case "demo.check" -> demoCheck(args, o);'


def test_record_json_writes_each_field_with_its_json_form() -> None:
    assert java.record_json(make_domain(types={"Info": INFO}), "Info") == [
        "  private static Object infoJson(Demo.Info i) {",
        "    Map<String, @Nullable Object> json = new LinkedHashMap<>();",
        '    json.put("uf", i.uf());',
        '    json.put("codes", i.codes());',
        '    json.put("note", Adapter.orNull(i.note()));',
        "    return json;",
        "  }",
        "",
    ]


def test_record_input_reads_an_optional_field_as_text_and_the_rest_as_fields() -> None:
    assert java.record_input(make_domain(types={"Info": INFO}), "Info") == [
        "  private static Demo.Info info(String fn, List<?> args, int index) {",
        "    var json = Adapter.object(fn, args, index, Demo.Info.class);",
        "    return new Demo.Info(",
        '        Adapter.field(json, "uf"),',
        '        Adapter.field(json, "codes"),',
        '        Adapter.string(json, "note"));',
        "  }",
        "",
    ]


def test_dispatch_file_has_the_switch_and_only_the_records_in_use() -> None:
    d = make_domain(
        [make_fn(params=[{"name": "info", "type": "record<Info>"}], returns="record<Out>")],
        types={"Info": {"uf": "uf"}, "Out": {"uf": "uf"}, "Unused": {"x": "string"}},
    )
    out = java.area_file(java.PACKAGES["core"], d)
    assert "package br.com.brasilinterface.conformance;" in out
    assert "import br.com.brasilinterface.Demo;" in out
    assert "final class GeneratedDemo {" in out
    assert 'case "demo.check" -> demoCheck(args);' in out
    assert "infoJson(" not in out
    assert "private static Demo.Info info(String fn, List<?> args, int index)" in out
    assert "private static Object outJson(Demo.Out i)" in out
    assert "unused" not in out.lower()
    assert 'default -> throw new IllegalArgumentException("unknown function: " + fn);' in out


def test_dispatch_file_imports_an_enum_option_from_the_library() -> None:
    fn = make_fn(options=[model.Option("mode", "enum<permissive,strict>", "permissive")])
    out = java.area_file(java.PACKAGES["core"], make_domain([fn]))
    assert "import br.com.brasilinterface.Mode;" in out
    assert 'Adapter.choice("demo.check", o, "mode", Mode.class).ifPresent(b::mode);' in out


def test_dispatch_file_reads_apis_options_from_client_options() -> None:
    fn = make_fn(options=[model.Option("baseUrl", "string", None)])
    out = java.area_file(java.PACKAGES["apis"], make_domain([fn], network=True))
    assert 'var options = Adapter.clientOptions("demo.check", o);' in out
    assert "import br.com.brasilinterface.apis.Demo;" in out
    assert "ClientOptions" not in out.split("final class Generated")[0]


def test_dispatch_file_wires_an_apis_option_of_its_own_with_the_client_options() -> None:
    provider = model.Option("provider", "enum<viaCep,brasilApi>", "viaCep")
    fn = make_fn(options=[provider, model.Option("baseUrl", "string", None)])
    out = java.area_file(java.PACKAGES["apis"], make_domain([fn], network=True))
    assert "import br.com.brasilinterface.apis.CheckOptions;" in out
    assert "import br.com.brasilinterface.apis.Provider;" in out
    assert 'b.clientOptions(Adapter.clientOptions("demo.check", o));' in out
    assert 'Adapter.choice("demo.check", o, "provider", Provider.class).ifPresent(b::provider);' in out
    assert "var options = b.build();" in out


def test_pin_field_stays_on_one_line_when_it_fits() -> None:
    assert java.pin_field("DEMO", "Supplier<Boolean>", "Demo::check") == [
        "  static final Supplier<Boolean> DEMO = Demo::check;"
    ]


def test_pin_field_breaks_after_the_equals_sign_when_only_the_target_does_not_fit() -> None:
    typ = "Function<" + "B" * 61 + ">"
    assert java.pin_field("DEMO", typ, "Demo::check") == [
        f"  static final {typ} DEMO =",
        "      Demo::check;",
    ]


def test_pin_field_breaks_after_the_type_when_the_head_does_not_fit() -> None:
    typ = "Function<" + "B" * 90 + ">"
    assert java.pin_field("DEMO", typ, "Demo::check") == [
        f"  static final {typ}",
        "      DEMO = Demo::check;",
    ]


def test_pins_gives_one_pin_without_options_and_one_more_with_them() -> None:
    d = make_domain()
    plain = java.pins(d, make_fn(params=[{"name": "a", "type": "string"}, {"name": "b", "type": "string"}]))
    assert plain == [
        (
            ["  static final BiFunction<String, String, Boolean> DEMO_CHECK = Demo::check;"],
            "BiFunction",
        )
    ]
    with_opts = java.pins(
        d,
        make_fn(
            params=[{"name": "a", "type": "string"}, {"name": "b", "type": "string"}],
            options=[model.Option("formatted", "bool", default=False)],
        ),
    )
    assert with_opts[1] == (
        [
            "  static final Function3<String, String, Demo.CheckOptions, Boolean> DEMO_CHECK_WITH_OPTIONS =",
            "      Demo::check;",
        ],
        "Function3",
    )


def test_pin_uses_a_supplier_for_no_parameters() -> None:
    lines, kind = java.pin(make_domain(), make_fn(params=[]), "DEMO", [])
    assert kind == "Supplier"
    assert lines == ["  static final Supplier<Boolean> DEMO = Demo::check;"]


def test_area_pins_imports_the_java_types_it_uses_and_the_shared_interfaces() -> None:
    params: list[model.Param] = [{"name": "a", "type": "string"}] * 2
    fn = make_fn(params=params, returns="optional<string>", options=[model.Option("x", "bool", default=False)])
    out = java.area_pins(java.PACKAGES["apis"], make_domain([fn], network=True))
    assert "final class PinsDemo {" in out
    assert "import java.util.Optional;" in out
    assert "import br.com.brasilinterface.apis.CheckOptions;" in out
    assert "ClientOptions" not in out
    assert "Function3<" in out
    assert "interface Function" not in out
    assert "import java.util.List;" not in out


def test_area_pins_imports_only_what_the_pins_name() -> None:
    fn = make_fn(params=[], returns="list<string>")
    out = java.area_pins(java.PACKAGES["core"], make_domain([fn]))
    assert "import java.util.function.Supplier;" in out
    assert "import java.util.List;" in out
    assert "Optional" not in out
    assert "import br.com.brasilinterface.Demo;" in out


def test_wider_file_is_a_top_level_interface_for_its_arity() -> None:
    out = java.wider_file(java.PACKAGES["core"], 3)
    assert "interface Function3<A, B, C, R> {" in out
    assert "  R apply(A a, B b, C c);" in out
    assert "class" not in out


def test_java_value_writes_a_string_or_a_list_of_strings() -> None:
    assert java.java_value("SP") == '"SP"'
    assert java.java_value(["SP", 'a"b']) == 'List.of("SP", "a\\"b")'


def test_key_table_is_a_map_of_strings_or_of_lists() -> None:
    assert java.key_table("UF", model.KeyTable("demo.R1", {"01": "SP", "02": "RJ"})) == [
        "  // demo.R1",
        "  static final Map<String, String> UF =",
        "      Map.ofEntries(",
        '          Map.entry("01", "SP"),',
        '          Map.entry("02", "RJ"));',
        "",
    ]
    lists = java.key_table("CODES", model.KeyTable("demo.R2", {"01": ["SP", "RJ"]}))
    assert lists[1] == "  static final Map<String, List<String>> CODES ="
    assert lists[3] == '          Map.entry("01", List.of("SP", "RJ")));'


def test_chunks_start_a_new_group_when_a_row_would_pass_the_limit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(java, "CHUNK", 5)
    assert java.chunks(["aaaa", "bbbb", "cc"]) == [["aaaa"], ["bbbb"], ["cc"]]
    assert java.chunks(["a"]) == [["a"]]


def test_wrap_breaks_a_long_row_after_a_space_with_a_backslash_and_keeps_its_text() -> None:
    assert java.wrap("1.101|short") == ["1.101|short"]
    assert java.wrap("x" * 89) == ["x" * 89]
    assert java.wrap("x" * 95) == ["x" * 89 + "\\", "x" * 6]
    row = "1.101|" + "palavra " * 20 + "fim"
    lines = java.wrap(row)
    assert len(lines) > 1
    assert all(line.endswith("\\") for line in lines[:-1])
    assert not lines[-1].endswith("\\")
    assert all(len(java.IND * 5) + len(line) <= java.WIDTH for line in lines)
    assert "".join(line.removesuffix("\\") for line in lines) == row


def test_wrap_writes_a_trailing_space_as_an_escape_so_the_text_block_keeps_it() -> None:
    assert java.wrap("1.101|a ") == ["1.101|a\\s"]
    assert java.wrap("1.101|a  ") == ["1.101|a \\s"]


def test_row_table_writes_rows_as_text_blocks_with_absent_cells_empty() -> None:
    table = model.RowTable("demo.R1", ["code", "name"], [["1", "a"], ["2", None]], large=False)
    assert java.row_table("ROWS", table) == [
        "  // demo.R1: code, name",
        "  static final List<String> ROWS =",
        "      List.of(",
        '          """',
        "          1|a",
        "          2|",
        '          """);',
        "",
    ]


def test_row_table_splits_rows_into_several_text_blocks(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(java, "CHUNK", 3)
    table = model.RowTable("demo.R1", ["code"], [["1"], ["2"]], large=False)
    lines = java.row_table("ROWS", table)
    assert sum('"""' in line for line in lines) == 4


def test_data_file_imports_list_and_map_only_when_the_body_uses_them() -> None:
    plain = java.data_file(java.PACKAGES["core"], "Data", ["  static final String X =", ""])
    assert "import java.util" not in plain
    tables = java.data_file(
        java.PACKAGES["core"],
        "Data",
        ["  static final List<String> A =", "  static final Map<String, String> B =", ""],
    )
    assert "import java.util.List;" in tables
    assert "import java.util.Map;" in tables


def test_data_routes_small_tables_to_one_class_and_large_ones_to_their_own(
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
            "codes": {"rule": "demo.R3", "values": {"01": ["SP"]}},
            "small": {"rule": "demo.R2", "columns": ["code"], "rows": [["1"]]},
            "big": {"rule": "demo.R9", "table": "data.big"},
        }
    )
    out = java.data(java.PACKAGES["core"], [domain])
    assert sorted(out) == ["Data.java", "DemoBigData.java"]
    assert "static final Map<String, String> DEMO_UF =" in out["Data.java"]
    assert "static final Map<String, List<String>> DEMO_CODES =" in out["Data.java"]
    assert "static final List<String> DEMO_SMALL =" in out["Data.java"]
    assert "static final List<String> ROWS =" in out["DemoBigData.java"]
    assert "source" not in out["DemoBigData.java"]


def test_render_writes_each_module_of_both_packages_with_the_header() -> None:
    core = make_domain([make_fn()], data={"uf": {"rule": "demo.R1", "values": {"01": "SP"}}})
    apis = make_domain([make_fn()], network=True)
    files = java.render([core, apis])
    assert sorted(files) == [
        "packages/java/apis/src/test/java/br/com/brasilinterface/apis/conformance/Generated.java",
        "packages/java/apis/src/test/java/br/com/brasilinterface/apis/conformance/GeneratedDemo.java",
        "packages/java/apis/src/test/java/br/com/brasilinterface/apis/conformance/PinsDemo.java",
        "packages/java/src/main/java/br/com/brasilinterface/Data.java",
        "packages/java/src/test/java/br/com/brasilinterface/conformance/Generated.java",
        "packages/java/src/test/java/br/com/brasilinterface/conformance/GeneratedDemo.java",
        "packages/java/src/test/java/br/com/brasilinterface/conformance/PinsDemo.java",
    ]
    for text in files.values():
        assert text.startswith(f"// {model.HEADER}\n\npackage br.com.brasilinterface")


def test_two_domains_give_two_area_files_and_one_index_line_each() -> None:
    bank = model.Domain("bank", make_domain().contract, [replace(make_fn(), id="bank.check", domain="bank")], {})
    cpf = model.Domain("cpf", make_domain().contract, [replace(make_fn(), id="cpf.check", domain="cpf")], {})
    files = java.render([bank, cpf])
    base = "packages/java/src/test/java/br/com/brasilinterface/conformance"
    assert {f"{base}/GeneratedBank.java", f"{base}/GeneratedCpf.java"} <= set(files)
    assert {f"{base}/PinsBank.java", f"{base}/PinsCpf.java"} <= set(files)
    index = files[f"{base}/Generated.java"].splitlines()
    assert [line for line in index if "dispatch(fn, args, o);" in line] == [
        '      case "bank" -> GeneratedBank.dispatch(fn, args, o);',
        '      case "cpf" -> GeneratedCpf.dispatch(fn, args, o);',
    ]


def test_render_skips_the_data_module_of_a_package_without_tables() -> None:
    files = java.render([make_domain([make_fn()], network=True)])
    assert not any(path.endswith("Data.java") for path in files)


def test_render_writes_the_real_spec_for_both_packages() -> None:
    files = java.render(model.load())
    assert "packages/java/apis/src/test/java/br/com/brasilinterface/apis/conformance/PinsIbge.java" in files
    assert "packages/java/src/main/java/br/com/brasilinterface/Data.java" in files
    assert "packages/java/src/main/java/br/com/brasilinterface/MunicipalityMunicipalitiesData.java" in files


def test_option_keys_table_of_one_function_breaks_only_after_the_equals_sign() -> None:
    assert java.option_keys([(make_domain(), make_fn())])[1:3] == [
        "  static final Map<String, Set<String>> OPTION_KEYS =",
        '      Map.ofEntries(Map.entry("demo.check", Set.of()));',
    ]


def test_option_keys_table_that_fits_stays_on_the_field_line() -> None:
    assert java.option_keys([(make_domain(), make_fn(op="x"))])[1] == (
        '  static final Map<String, Set<String>> OPTION_KEYS = Map.ofEntries(Map.entry("demo.x", Set.of()));'
    )
