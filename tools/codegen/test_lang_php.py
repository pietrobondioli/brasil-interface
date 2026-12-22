"""Tests for the PHP backend: every branch of langs/php.py, and the exact text it writes."""

import pytest

from tools.codegen import model
from tools.codegen.langs import php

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


def test_lit_writes_null_bools_numbers_and_strings() -> None:
    assert php.lit(None) == "null"
    assert php.lit(v=True) == "true"
    assert php.lit(v=False) == "false"
    assert php.lit(7) == "7"
    assert php.lit("DF") == "'DF'"


def test_lit_escapes_a_quote_and_a_backslash() -> None:
    assert php.lit("it's") == "'it\\'s'"
    assert php.lit("a\\b") == "'a\\\\b'"


def test_lit_writes_a_list_and_a_nested_list() -> None:
    assert php.lit([]) == "[]"
    assert php.lit(["DF", ["GO"]]) == "['DF', ['GO']]"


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


def test_call_passes_the_arguments_then_the_options_by_name() -> None:
    options = [
        model.Option("formatted", "bool", default=False),
        model.Option("base_url", "string", default=None),
    ]
    fn = make_fn(
        params=[{"name": "info", "type": "record<Info>"}, {"name": "value", "type": "string"}],
        options=options,
    )
    assert php.call(CORE, make_domain(), fn) == (
        "Demo::check(self::info('demo.check', 'info', $args[0]), self::argText('demo.check', 'value', $args[1]), "
        "formatted: self::flag('demo.check', $options, 'formatted', false), "
        "base_url: self::optionalText('demo.check', $options, 'base_url', null))"
    )


def test_an_enum_option_becomes_a_case_of_its_enum() -> None:
    mode = model.Option("mode", "enum<strict,loose>", default="strict")
    want = (
        r"mode: \BrasilInterface\Mode::tryFrom(self::text('demo.check', $options, 'mode', 'strict'))"
        r" ?? throw \BrasilInterface\BrasilInterfaceException::badArgument("
        r"'demo.check', 'mode', 'C-OPT-2', 'mode is not a known value')"
    )
    assert php.option(CORE, "demo.check", mode) == want


def test_helper_lines_checks_the_type_and_throws_invalid_argument() -> None:
    for name, (typ, test, want) in php.HELPERS.items():
        text = "\n".join(php.helper_lines(CORE, name))
        signature = f"    private static function {name}(string $fn, array $given, string $name, {typ} $default): {typ}"
        assert signature in text
        assert f"        if ({test}) {{" in text
        assert f'{want}");' in text
        assert r"\BrasilInterface\BrasilInterfaceException::badArgument($fn, $name, " in text


def test_helper_lines_uses_the_apis_exception_in_the_apis_package() -> None:
    text = "\n".join(php.helper_lines(APIS, "flag"))
    assert r"\BrasilInterface\Apis\BrasilInterfaceApiException::badArgument($fn, $name, " in text


def test_field_helper_reads_an_optional_field_as_optional_text() -> None:
    assert php.field_helper("string") == "text"
    assert php.field_helper("optional<string>") == "optionalText"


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
        "            code: self::text($fn, $given, 'code', ''),",
        "            note: self::optionalText($fn, $given, 'note', null),",
        "        );",
        "    }",
        "",
    ]


def test_helpers_writes_only_the_readers_and_records_in_use() -> None:
    fn = make_fn(
        params=[{"name": "info", "type": "record<Info>"}],
        options=[model.Option("formatted", "bool", default=False)],
    )
    text = "\n".join(php.helpers(CORE, [make_domain([fn], types={"Info": INFO})]))
    assert "private static function info(" in text
    assert "private static function flag(" in text
    assert "private static function text(" in text
    assert "private static function optionalText(" in text
    assert "private static function seconds(" not in text


def test_helpers_for_a_function_with_no_record_or_option_is_the_text_helper_only() -> None:
    assert php.helpers(CORE, [make_domain([make_fn()])]) == php.ARG_TEXT


def test_registry_has_one_arm_per_function_and_a_default_that_throws() -> None:
    fn = make_fn(options=[model.Option("formatted", "bool", default=False)])
    text = php.registry(CORE, [make_domain([fn])])
    assert f"// {model.HEADER}" in text
    assert "namespace BrasilInterface\\Generated;" in text
    assert "use BrasilInterface\\Demo;" in text
    arm = (
        "'demo.check' => Demo::check(self::argText('demo.check', 'value', $args[0]), "
        "formatted: self::flag('demo.check', $options, 'formatted', false)),"
    )
    assert f"            {arm}" in text
    assert r'            default => throw new \LogicException("unknown function: {$fn}"),' in text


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


def test_pins_lists_every_closure_in_one_check_method() -> None:
    text = php.pins(CORE, [make_domain([make_fn()])])
    assert "final class Pins" in text
    assert "use BrasilInterface\\Demo;" in text
    assert "        return [\n            $demoCheck,\n        ];\n    }\n}\n" in text


def test_table_lines_writes_a_key_table_as_a_map() -> None:
    table = model.KeyTable("the rule", {"DF": "x", "GO": ["a", "b"]})
    assert php.table_lines("uf_names", table) == [
        "    /** the rule */",
        "    public const UF_NAMES = [",
        "        'DF' => 'x',",
        "        'GO' => ['a', 'b'],",
        "    ];",
        "",
    ]


def test_table_lines_writes_a_row_table_with_absent_cells_as_null() -> None:
    table = model.RowTable("the rule", ["code", "name"], [["DF", "Brasilia"], ["GO", None]], large=False)
    assert php.table_lines("cities", table) == [
        "    /** the rule: code, name. @var list<array{string, string|null}> */",
        "    public const CITIES = [",
        "        ['DF', 'Brasilia'],",
        "        ['GO', null],",
        "    ];",
        "",
    ]


def test_table_lines_types_a_row_cell_as_string_when_no_row_is_absent() -> None:
    table = model.RowTable("the rule", ["code"], [["DF"]], large=False)
    assert php.table_lines("cities", table)[0] == "    /** the rule: code. @var list<array{string}> */"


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
        "packages/php/src/Generated/Pins.php",
        "packages/php/src/Generated/DemoData.php",
        "packages/php/apis/src/Generated/Registry.php",
        "packages/php/apis/src/Generated/Pins.php",
    }
    assert all(text.startswith("<?php") for text in files.values())


def test_render_writes_the_real_spec_for_both_packages() -> None:
    files = php.render(model.load())
    assert "packages/php/src/Generated/Registry.php" in files
    assert "packages/php/apis/src/Generated/Registry.php" in files
    assert all(f"// {model.HEADER}" in text for text in files.values())


def test_options_lines_lists_each_function_with_its_declared_options_sorted_by_id() -> None:
    fn = make_fn(
        options=[model.Option("obfuscate", "bool", default=False), model.Option("formatted", "bool", default=False)]
    )
    assert php.options_lines([make_domain([fn, make_fn("alpha")])]) == [
        "    /** The option names each function declares. The JSON boundary refuses any other key (C-OPT-1). */",
        "    public const OPTIONS = [",
        "        'demo.alpha' => [],",
        "        'demo.check' => ['formatted', 'obfuscate'],",
        "    ];",
        "",
        "    /** @return list<string> */",
        "    public static function options(string $fn): array",
        "    {",
        r'        return self::OPTIONS[$fn] ?? throw new \LogicException("unknown function: {$fn}");',
        "    }",
        "",
    ]
