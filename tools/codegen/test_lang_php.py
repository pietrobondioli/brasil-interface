"""Tests for the PHP backend: registry arms, helpers, signature pins, data files and the rendered files."""

import pytest

from tools.codegen import model
from tools.codegen.langs import php


def make_fn(
    op: str = "check",
    params: list[model.Param] | None = None,
    options: list[model.Option] | None = None,
    returns: str = "bool",
) -> model.Function:
    """Return a demo function with the given parameters, options and return type."""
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


def make_domain(functions: list[model.Function], data: dict[str, model.DataTable] | None = None) -> model.Domain:
    """Return a demo domain with the given functions and data tables."""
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


def test_lit_writes_bools_strings_and_nested_lists() -> None:
    assert php.lit(v=True) == "true"
    assert php.lit(v=False) == "false"
    assert php.lit("DF") == "'DF'"
    assert php.lit(["DF", ["GO"]]) == "['DF', ['GO']]"


def test_lit_refuses_a_string_with_a_quote_or_a_backslash() -> None:
    with pytest.raises(SystemExit, match="unsupported value"):
        php.lit("it's")
    with pytest.raises(SystemExit, match="unsupported value"):
        php.lit("a\\b")


def test_lit_refuses_a_number() -> None:
    with pytest.raises(SystemExit, match="unsupported value 1"):
        php.lit(1)


def test_ret_type_maps_scalars_and_records_to_the_package_class() -> None:
    assert php.ret_type("string") == "string"
    assert php.ret_type("bool") == "bool"
    assert php.ret_type("record<Cpf>") == "\\BrasilInterface\\Cpf"


def test_ret_type_refuses_an_unknown_type() -> None:
    with pytest.raises(SystemExit, match="no PHP type for int"):
        php.ret_type("int")


def test_helper_is_text_for_an_enum_and_flag_for_a_bool() -> None:
    assert php.helper(model.Option("mode", "enum<strict,loose>", default="strict")) == "text"
    assert php.helper(model.Option("obfuscate", "bool", default=False)) == "flag"


def test_call_passes_positional_arguments_then_named_options() -> None:
    fn = make_fn(options=[model.Option("obfuscate", "bool", default=False)])
    assert php.call(make_domain([]), fn) == (
        "Demo::check($args[0], obfuscate: self::flag('demo.check', $options, 'obfuscate', false))"
    )


def test_call_without_options_has_only_positional_arguments() -> None:
    fn = make_fn(params=[])
    assert php.call(make_domain([]), fn) == "Demo::check()"


def test_helper_lines_for_a_flag_check_the_bool_type() -> None:
    lines = php.helper_lines("flag")
    assert lines[1] == "    private static function flag(string $fn, array $options, string $name, bool $default): bool"
    assert "        if (is_bool($value)) {" in lines
    assert any("must be true or false" in line for line in lines)


def test_helper_lines_for_text_check_the_string_type() -> None:
    lines = php.helper_lines("text")
    assert (
        lines[1]
        == "    private static function text(string $fn, array $options, string $name, string $default): string"
    )
    assert "        if (is_string($value)) {" in lines
    assert any("must be a string" in line for line in lines)


def test_helpers_are_only_the_kinds_the_options_use() -> None:
    assert php.helpers([make_domain([make_fn()])]) == []
    flag_only = make_fn(options=[model.Option("obfuscate", "bool", default=False)])
    assert [line for line in php.helpers([make_domain([flag_only])]) if "function" in line] == [
        "    private static function flag(string $fn, array $options, string $name, bool $default): bool"
    ]
    both = make_fn(
        options=[
            model.Option("obfuscate", "bool", default=False),
            model.Option("mode", "enum<strict,loose>", default="strict"),
        ]
    )
    assert [line for line in php.helpers([make_domain([both])]) if "function" in line] == [
        "    private static function flag(string $fn, array $options, string $name, bool $default): bool",
        "    private static function text(string $fn, array $options, string $name, string $default): string",
    ]


def test_registry_has_the_header_one_arm_per_function_and_the_default_arm() -> None:
    out = php.registry([make_domain([make_fn(), make_fn(op="format", params=[])])])
    assert out.startswith(f"<?php\n\n// {model.HEADER}\n\ndeclare(strict_types=1);\n")
    assert "            'demo.check' => Demo::check($args[0])," in out
    assert "            'demo.format' => Demo::format()," in out
    assert '            default => throw new \\LogicException("unknown function: {$fn}"),' in out
    assert out.endswith("}\n")


def test_pin_for_a_plain_function_types_every_parameter_as_mixed() -> None:
    assert php.pin(make_domain([]), make_fn()) == [
        "        /** @var \\Closure(mixed): bool $demoCheck */",
        "        $demoCheck = Demo::check(...);",
    ]


def test_pin_types_an_enum_option_as_its_enum_or_string_and_a_bool_option_as_bool() -> None:
    fn = make_fn(
        options=[
            model.Option("obfuscate", "bool", default=False),
            model.Option("mode", "enum<strict,loose>", default="strict"),
        ]
    )
    assert php.pin(make_domain([]), fn)[0] == (
        "        /** @var \\Closure(mixed, bool=, \\BrasilInterface\\Mode|string=): bool $demoCheck */"
    )


def test_pins_returns_every_closure_in_a_list() -> None:
    out = php.pins([make_domain([make_fn(), make_fn(op="format", params=[])])])
    assert "    /** @return list<\\Closure> */" in out
    assert "            $demoCheck," in out
    assert "            $demoFormat," in out
    assert out.count("(...);") == 2


def test_data_file_has_one_constant_per_table_with_its_values() -> None:
    tables: dict[str, model.DataTable] = {
        "regions": {"rule": "demo.R1", "values": {"1": ["DF"], "5": []}},
    }
    out = php.data_file(make_domain([], tables), tables)
    assert out.startswith(f"<?php\n\n// {model.HEADER}\n")
    assert (
        "final class DemoData\n{\n    public const REGIONS = [\n        '1' => ['DF'],\n        '5' => [],\n    ];\n}\n"
        in out
    )


def test_render_writes_the_registry_and_pins_and_a_data_file_only_for_tables() -> None:
    plain = make_domain([make_fn()])
    with_data = make_domain([make_fn()], {"regions": {"rule": "demo.R1", "values": {"1": ["DF"]}}})
    assert sorted(php.render([plain])) == [
        "packages/php/src/Generated/Pins.php",
        "packages/php/src/Generated/Registry.php",
    ]
    assert sorted(php.render([with_data])) == [
        "packages/php/src/Generated/DemoData.php",
        "packages/php/src/Generated/Pins.php",
        "packages/php/src/Generated/Registry.php",
    ]


def test_render_of_the_real_spec_has_the_registry_pins_and_each_data_file() -> None:
    domains = model.load()
    out = php.render(domains)
    with_tables = {f"packages/php/src/Generated/{php.cls(d)}Data.php" for d in domains if d.contract.get("data")}
    assert set(out) == {
        "packages/php/src/Generated/Registry.php",
        "packages/php/src/Generated/Pins.php",
        *with_tables,
    }
    for path in with_tables:
        assert "public const" in out[path]
