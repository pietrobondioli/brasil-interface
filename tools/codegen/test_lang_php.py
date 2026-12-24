"""Tests for the PHP backend: every branch of langs/php.py, and the exact text it writes."""

import pytest

from tools.codegen import model
from tools.codegen.langs import _php_tables, php

CORE = php.PACKAGES["core"]
APIS = php.PACKAGES["apis"]
INFO = {"code": "string", "note": "optional<string>"}


def make_fn(
    op: str = "check",
    params: list[model.Param] | None = None,
    options: list[model.Option] | None = None,
    returns: str = "bool",
) -> model.Function:
    """Return function demo.<op>; one string parameter unless `params` is given."""
    return model.Function(
        id=f"demo.{op}",
        domain="demo",
        op=op,
        kind="predicate",
        params=[{"name": "value", "type": "string"}] if params is None else params,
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
    data: dict[str, model.DataTable] | None = None,
    types: dict[str, dict[str, str]] | None = None,
    *,
    network: bool = False,
    domain_id: str = "demo",
) -> model.Domain:
    """Return domain `domain_id` (demo by default) with the given functions, data and types. `network` makes it apis."""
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
    return model.Domain(domain_id, contract, functions or [], types or {})


def test_lit_writes_null_bools_numbers_and_strings() -> None:
    assert _php_tables.lit(None) == "null"
    assert _php_tables.lit(v=True) == "true"
    assert _php_tables.lit(v=False) == "false"
    assert _php_tables.lit(7) == "7"
    assert _php_tables.lit("DF") == "'DF'"


def test_lit_escapes_a_quote_and_a_backslash() -> None:
    assert _php_tables.lit("it's") == "'it\\'s'"
    assert _php_tables.lit("a\\b") == "'a\\\\b'"


def test_lit_writes_a_list_and_a_nested_list() -> None:
    assert _php_tables.lit([]) == "[]"
    assert _php_tables.lit(["DF", ["GO"]]) == "['DF', ['GO']]"


def test_php_type_maps_scalars_lists_optionals_and_records_to_the_package_class() -> None:
    assert php.php_type(CORE, "decimal") == "string"
    assert php.php_type(CORE, "int") == "int"
    assert php.php_type(CORE, "list<string>") == "list<string>"
    assert php.php_type(CORE, "optional<string>") == "string|null"
    assert php.php_type(CORE, "record<Info>") == r"\BrasilInterface\Info"
    assert php.php_type(APIS, "record<Info>") == r"\BrasilInterface\Apis\Info"
    assert php.php_type(CORE, "list<record<Info>>") == r"list<\BrasilInterface\Info>"


def test_php_type_refuses_a_type_with_no_php_form() -> None:
    with pytest.raises(SystemExit, match="no PHP type for martian"):
        php.php_type(CORE, "martian")


def test_helper_reads_a_flag_a_number_an_enum_and_text() -> None:
    assert php.helper(model.Option("formatted", "bool", default=False)) == "flag"
    assert php.helper(model.Option("timeout", "int", default=10)) == "seconds"
    assert php.helper(model.Option("mode", "enum<strict,loose>", default="strict")) == "text"
    assert php.helper(model.Option("base_url", "string", default=None)) == "optionalText"


def test_default_is_null_for_optional_text_and_the_contract_value_otherwise() -> None:
    assert php.default(model.Option("base_url", "string", default="x")) is None
    assert php.default(model.Option("formatted", "bool", default=False)) is False


def test_call_reads_the_options_then_the_other_arguments_then_the_value() -> None:
    options = [
        model.Option("formatted", "bool", default=False),
        model.Option("base_url", "string", default=None),
    ]
    fn = make_fn(
        params=[
            {"name": "info", "type": "record<Info>"},
            {"name": "text", "type": "string"},
            {"name": "uf", "type": "string"},
        ],
        options=options,
    )
    assert php.call(CORE, make_domain(), fn) == (
        r"Demo::check(formatted: \BrasilInterface\Generated\Readers::flag('demo.check', $options, 'formatted', false), "
        r"base_url: \BrasilInterface\Generated\Readers::optionalText('demo.check', $options, 'base_url', null), "
        r"text: \BrasilInterface\Generated\Readers::argText('text', $args[1]), "
        r"uf: \BrasilInterface\Generated\Readers::argUf('demo.check', $args[2], 'C-NORM-9'), "
        r"info: self::info('demo.check', 'info', $args[0]))"
    )


def test_an_enum_option_becomes_a_case_of_its_enum() -> None:
    mode = model.Option("mode", "enum<strict,loose>", default="strict")
    want = (
        r"mode: \BrasilInterface\Mode::tryFrom("
        r"\BrasilInterface\Generated\Readers::text('demo.check', $options, 'mode', 'strict'))"
        r" ?? throw \BrasilInterface\BrasilInterfaceException::badArgument("
        r"'demo.check', 'mode', 'C-OPT-2', 'mode is not a known value')"
    )
    assert php.option(CORE, "demo.check", mode) == want


def test_helper_lines_checks_the_type_and_throws_invalid_argument() -> None:
    for name, (typ, test, want) in php.HELPERS.items():
        text = "\n".join(php.helper_lines(CORE, name))
        signature = f"    public static function {name}(string $fn, array $given, string $name, {typ} $default): {typ}"
        assert signature in text
        assert f"        if ({test}) {{" in text
        assert f'{want}");' in text
        assert r"\BrasilInterface\BrasilInterfaceException::badArgument($fn, $name, " in text


def test_helper_lines_uses_the_apis_exception_in_the_apis_package() -> None:
    text = "\n".join(php.helper_lines(APIS, "flag"))
    assert r"\BrasilInterface\Apis\BrasilInterfaceApiException::badArgument($fn, $name, " in text


def test_record_rules_names_the_spec_rule_of_pix_code_input_and_keeps_the_option_rules_for_the_rest() -> None:
    assert php.record_rules("PixCodeInput") == ("pixCode.R34", "pixCode.R34")
    assert php.record_rules("Info") == ("C-OPT-1", "C-OPT-2")


def test_record_field_readers_refuse_a_field_that_is_not_text_with_the_rule() -> None:
    text = "\n".join(php.record_field_readers(CORE))
    assert "public static function requiredField(string $fn, array $given, string $name, string $rule): string" in text
    assert "public static function optionalField(string $fn, array $given, string $name, string $rule): ?string" in text
    assert text.count("throw \\BrasilInterface\\BrasilInterfaceException::badArgument($fn, $name, $rule, ") == 2


def test_record_lines_reads_each_field_and_defaults_an_absent_optional_to_null() -> None:
    assert php.record_lines(CORE, make_domain(types={"Info": INFO}), "Info") == [
        r"    private static function info(string $fn, string $arg, mixed $json): \BrasilInterface\Info",
        "    {",
        r"        if (!$json instanceof \stdClass) {",
        (
            r"            throw \BrasilInterface\BrasilInterfaceException::badArgument("
            r'$fn, $arg, "C-OPT-1", "{$arg} must be an object");'
        ),
        "        }",
        "        $given = get_object_vars($json);",
        "        $unknown = array_diff_key($given, array_flip(['code', 'note']));",
        "        if ($unknown !== []) {",
        "            $key = (string) array_key_first($unknown);",
        (
            r"            throw \BrasilInterface\BrasilInterfaceException::badArgument("
            r'$fn, $key, "C-OPT-1", "unknown field {$key}");'
        ),
        "        }",
        "",
        r"        return new \BrasilInterface\Info(",
        r"            code: \BrasilInterface\Generated\Readers::requiredField($fn, $given, 'code', 'C-OPT-2'),",
        r"            note: \BrasilInterface\Generated\Readers::optionalField($fn, $given, 'note', 'C-OPT-2'),",
        "        );",
        "    }",
        "",
    ]


def test_readers_holds_only_the_readers_the_package_uses() -> None:
    text = php.readers(CORE, [make_domain([make_fn()])])
    assert "final class Readers" in text
    assert "public static function argText(" in text
    assert "public static function flag(" not in text
    assert "public static function seconds(" not in text


def test_readers_adds_each_option_and_field_kind_in_use() -> None:
    fn = make_fn(
        params=[{"name": "info", "type": "record<Info>"}],
        options=[model.Option("formatted", "bool", default=False), model.Option("timeout", "int", default=10)],
    )
    text = php.readers(CORE, [make_domain([fn], types={"Info": INFO})])
    for name in ("flag", "seconds", "requiredField", "optionalField"):
        assert f"    public static function {name}(" in text
    assert "public static function text(" not in text
    assert "public static function argText(" not in text


def test_record_functions_are_the_records_a_domain_uses_only() -> None:
    fn = make_fn(params=[{"name": "info", "type": "record<Info>"}])
    text = "\n".join(php.record_functions(CORE, make_domain([fn], types={"Info": INFO, "Unused": INFO})))
    assert "private static function info(" in text
    assert "unused(" not in text


def test_registry_area_gives_a_closure_per_function_and_its_declared_options() -> None:
    fn = make_fn(options=[model.Option("formatted", "bool", default=False)])
    text = php.registry_area(CORE, make_domain([fn]))
    assert f"// {model.HEADER}" in text
    assert "namespace BrasilInterface\\Generated;" in text
    assert "use BrasilInterface\\Demo;" in text
    assert "final class DemoRegistry" in text
    entry = php.call_entry(CORE, make_domain([fn]), fn)
    assert f"\n{entry}\n" in text
    assert entry.startswith("            'demo.check' => static fn(array $args, array $options): mixed => Demo::check(")
    assert "default" not in text


def test_registry_index_merges_each_area_and_does_the_one_unknown_id_lookup() -> None:
    text = php.registry(CORE, [make_domain([make_fn()]), make_domain([make_fn("alpha")], domain_id="other")])
    assert "            ...DemoRegistry::calls(),\n            ...OtherRegistry::calls(),\n" in text
    assert "            ...DemoRegistry::options(),\n            ...OtherRegistry::options(),\n" in text
    assert "self::calls()[$fn] ?? throw new \\LogicException" in text
    assert "public static function call(string $fn, array $args, array $options): mixed" in text


def test_pin_gives_a_typed_closure_for_each_argument_option_and_return() -> None:
    fn = make_fn(
        params=[{"name": "value", "type": "string"}, {"name": "info", "type": "record<Info>"}],
        options=[
            model.Option("mode", "enum<strict,loose>", default="strict"),
            model.Option("formatted", "bool", default=False),
        ],
        returns="optional<record<Info>>",
    )
    assert php.pin(CORE, make_domain([fn]), fn) == [
        (
            r"        /** @var \Closure(string, \BrasilInterface\Info, \BrasilInterface\Mode=, bool=): "
            r"(\BrasilInterface\Info|null) $demoCheck */"
        ),
        "        $demoCheck = Demo::check(...);",
    ]


def test_pins_area_gives_every_closure_to_one_check_method() -> None:
    text = php.pins_area(CORE, make_domain([make_fn()]))
    assert "final class DemoPins" in text
    assert "use BrasilInterface\\Demo;" in text
    assert "        return [\n            $demoCheck,\n        ];\n    }\n}\n" in text


def test_pins_index_joins_the_check_of_every_area() -> None:
    text = php.pins(CORE, [make_domain([make_fn()]), make_domain([make_fn("alpha")], domain_id="other")])
    assert "final class Pins" in text
    assert "            ...DemoPins::check(),\n            ...OtherPins::check(),\n" in text


def test_table_lines_writes_a_key_table_as_a_map() -> None:
    table = model.KeyTable("the rule", {"DF": "x", "GO": ["a", "b"]})
    assert _php_tables.table_lines("uf_names", table) == [
        "    /** the rule */",
        "    public const UF_NAMES = [",
        "        'DF' => 'x',",
        "        'GO' => ['a', 'b'],",
        "    ];",
        "",
    ]


def test_table_lines_writes_a_row_table_with_absent_cells_as_null() -> None:
    table = model.RowTable("the rule", ["code", "name"], [["DF", "Brasilia"], ["GO", None]], large=False)
    assert _php_tables.table_lines("cities", table) == [
        "    /** the rule: code, name. @var list<array{string, string|null}> */",
        "    public const CITIES = [",
        "        ['DF', 'Brasilia'],",
        "        ['GO', null],",
        "    ];",
        "",
    ]


def test_table_lines_types_a_row_cell_as_string_when_no_row_is_absent() -> None:
    table = model.RowTable("the rule", ["code"], [["DF"]], large=False)
    assert _php_tables.table_lines("cities", table)[0] == "    /** the rule: code. @var list<array{string}> */"


def test_table_lines_keys_a_row_table_by_each_key_column_and_skips_a_null_key() -> None:
    table = model.RowTable("the rule", ["ispb", "code"], [["1", "001"], ["2", None]], large=False)
    assert _php_tables.table_lines("banks", table, ("ispb", "code")) == [
        "    /** the rule: keyed by ispb. @var array<array-key, array{string, string|null}> */",
        "    public const BANKS = [",
        "        '1' => ['1', '001'],",
        "        '2' => ['2', null],",
        "    ];",
        "",
        "    /** the rule: keyed by code. @var array<array-key, array{string, string|null}> */",
        "    public const BANKS_BY_CODE = [",
        "        '001' => ['1', '001'],",
        "    ];",
        "",
    ]


def test_table_lines_refuses_a_repeated_key() -> None:
    table = model.RowTable("the rule", ["code"], [["DF"], ["DF"]], large=False)
    with pytest.raises(SystemExit, match="repeats"):
        _php_tables.table_lines("cities", table, ("code",))


def test_table_lines_refuses_a_key_that_is_not_text() -> None:
    table = model.RowTable("the rule", ["code"], [[["DF"]]], large=False)
    with pytest.raises(SystemExit, match="must be text"):
        _php_tables.table_lines("cities", table, ("code",))


def test_municipality_groups_refuses_an_area_code_with_no_municipality() -> None:
    muni = model.RowTable("the rule", ["code", "name", "uf"], [["1100015", "A", "RO"]], large=False)
    areas = model.RowTable(
        "the rule", ["code", "ddd", "uf"], [["1100015", "69", "RO"], ["9999999", "69", "RO"]], large=False
    )
    with pytest.raises(SystemExit, match=r"9999999'.*does not have"):
        _php_tables.municipality_groups(muni, areas)


def test_municipality_groups_gives_the_codes_of_each_uf_and_ddd_in_table_order() -> None:
    muni_rows: list[list[str | list[str] | None]] = [["1100015", "A", "RO"], ["1100023", "B", "RO"]]
    muni = model.RowTable("the rule", ["code", "name", "uf"], muni_rows, large=False)
    codes = ("1100015", "1100023")
    areas = model.RowTable("the rule", ["code", "ddd", "uf"], [[c, "69", "RO"] for c in codes], large=False)
    assert _php_tables.municipality_groups(muni, areas) == [
        ("CODES_BY_UF", {"RO": ["1100015", "1100023"]}),
        ("CODES_BY_DDD", {"69": ["1100015", "1100023"]}),
    ]


def test_grouped_refuses_an_area_table_that_is_a_key_map() -> None:
    d = make_domain(domain_id="areaCode", data={"areaCodes": {"rule": "the rule", "values": {"DF": "x"}}})
    with pytest.raises(SystemExit, match=r"must have rows"):
        _php_tables.grouped(d)


def test_data_file_holds_one_constant_per_table_in_its_own_class() -> None:
    d = make_domain(data={"uf_names": {"rule": "the rule", "values": {"DF": "x"}}})
    assert php.data_file(CORE, d).endswith(
        "final class DemoData\n{\n    /** the rule */\n    public const UF_NAMES = [\n        'DF' => 'x',\n    ];\n}\n"
    )


def test_render_writes_each_package_and_its_data_only_when_it_has_tables() -> None:
    core = make_domain([make_fn()], data={"uf_names": {"rule": "the rule", "values": {"DF": "x"}}})
    apis = make_domain([make_fn()], network=True)
    files = php.render([core, apis])
    assert set(files) == {
        "packages/php/src/Generated/Registry.php",
        "packages/php/src/Generated/Readers.php",
        "packages/php/src/Generated/Pins.php",
        "packages/php/src/Generated/DemoRegistry.php",
        "packages/php/src/Generated/DemoPins.php",
        "packages/php/src/Generated/DemoData.php",
        "packages/php/apis/src/Generated/Registry.php",
        "packages/php/apis/src/Generated/Readers.php",
        "packages/php/apis/src/Generated/Pins.php",
        "packages/php/apis/src/Generated/DemoRegistry.php",
        "packages/php/apis/src/Generated/DemoPins.php",
    }
    assert all(text.startswith("<?php") for text in files.values())


def test_two_domains_give_two_area_files_and_one_index_line_each() -> None:
    files = php.render([make_domain([make_fn()]), make_domain([make_fn("alpha")], domain_id="other")])
    registry = files["packages/php/src/Generated/Registry.php"]
    pins = files["packages/php/src/Generated/Pins.php"]
    assert "packages/php/src/Generated/DemoRegistry.php" in files
    assert "packages/php/src/Generated/OtherRegistry.php" in files
    assert registry.count("...DemoRegistry::calls(),") == 1
    assert registry.count("...OtherRegistry::calls(),") == 1
    assert pins.count("...DemoPins::check(),") == 1
    assert pins.count("...OtherPins::check(),") == 1


def test_render_writes_the_real_spec_for_both_packages() -> None:
    files = php.render(model.load())
    assert "packages/php/src/Generated/Registry.php" in files
    assert "packages/php/apis/src/Generated/Registry.php" in files
    assert all(f"// {model.HEADER}" in text for text in files.values())


def test_registry_area_lists_each_function_with_its_declared_options_sorted_by_id() -> None:
    fn = make_fn(
        options=[model.Option("obfuscate", "bool", default=False), model.Option("formatted", "bool", default=False)]
    )
    text = php.registry_area(CORE, make_domain([fn, make_fn("alpha")]))
    assert (
        "    public static function options(): array\n    {\n        return [\n"
        "            'demo.alpha' => [],\n"
        "            'demo.check' => ['formatted', 'obfuscate'],\n"
        "        ];"
    ) in text
