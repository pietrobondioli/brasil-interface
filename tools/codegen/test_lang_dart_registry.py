"""Tests for the Dart registry entries: the argument reads, the predicate guard, and the result conversion."""

from tools.codegen import model
from tools.codegen.langs import dart
from tools.codegen.test_lang_dart import APIS, CORE, make_domain, make_fn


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
