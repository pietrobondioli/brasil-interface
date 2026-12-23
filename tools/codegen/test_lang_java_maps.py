"""Tests for the maps by function id of the Java backend: the option keys and the arguments."""

from tools.codegen.langs import java
from tools.codegen.model import Function, Option, Param


def make_fn(op: str, params: list[Param] | None = None, options: list[Option] | None = None) -> Function:
    """Return function demo.<op> with the given arguments and options."""
    return Function(
        id=f"demo.{op}",
        domain="demo",
        op=op,
        kind="predicate",
        params=params or [],
        options=options or [],
        returns="bool",
        errors=[],
        summary={"en": "Checks.", "pt-BR": "Checks."},
        rules=[],
        provenance="official",
        mcp_tool="validate",
    )


def test_option_keys_lists_every_function_with_its_sorted_keys() -> None:
    options = [Option("uf", "uf", None), Option("mode", "enum<permissive,strict>", None)]
    assert java.option_keys([make_fn("other"), make_fn("check", options=options)]) == [
        "  /** The option keys each function declares. The JSON boundary rejects any other (C-OPT-1). */",
        "  static final Map<String, Set<String>> OPTION_KEYS =",
        "      Map.ofEntries(",
        '          Map.entry("demo.check", Set.of("mode", "uf")), Map.entry("demo.other", Set.of()));',
        "",
    ]


def test_param_names_lists_the_arguments_in_order() -> None:
    params: list[Param] = [{"name": "value", "type": "string"}, {"name": "uf", "type": "uf"}]
    assert java.param_names([make_fn("check", params)]) == [
        "  /** The arguments of each function, in order. */",
        "  static final Map<String, List<String>> PARAMS =",
        '      Map.ofEntries(Map.entry("demo.check", List.of("value", "uf")));',
        "",
    ]


def test_a_map_that_fits_stays_on_the_field_line() -> None:
    assert java.option_keys([make_fn("x")])[1] == (
        '  static final Map<String, Set<String>> OPTION_KEYS = Map.ofEntries(Map.entry("demo.x", Set.of()));'
    )


def test_a_map_wider_than_a_line_has_one_entry_per_line() -> None:
    entries = [(f"demo.{letter * 30}", "Set.of()") for letter in "ba"]
    assert java.map_field("Set<String>", "KEYS", entries) == [
        "  static final Map<String, Set<String>> KEYS =",
        "      Map.ofEntries(",
        f'          Map.entry("demo.{"a" * 30}", Set.of()),',
        f'          Map.entry("demo.{"b" * 30}", Set.of()));',
        "",
    ]
