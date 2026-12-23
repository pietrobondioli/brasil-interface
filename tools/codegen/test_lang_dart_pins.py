"""Tests for the Dart pins: one typedef and const tear-off per function, wrapped where dart format wraps."""

from tools.codegen import model
from tools.codegen.langs import dart
from tools.codegen.test_lang_dart import APIS, CORE, make_domain, make_fn, strings


def test_pin_declares_a_typedef_and_a_const_tear_off() -> None:
    assert dart.pin(CORE, make_domain([]), make_fn()) == [
        "typedef PinDemoCheck = bool Function(String value);",
        "const PinDemoCheck pinDemoCheck = demo.check;",
    ]


def test_pin_of_an_apis_function_returns_a_future() -> None:
    lines = dart.pin(APIS, make_domain([]), make_fn(returns="string"))
    assert lines[0] == "typedef PinDemoCheck = Future<String> Function(String value);"


def test_pin_adds_the_named_options_to_the_signature() -> None:
    fn = make_fn(options=[model.Option("obfuscate", "bool", default=False)])
    assert dart.pin(CORE, make_domain([]), fn)[0] == (
        "typedef PinDemoCheck = bool Function(String value, {bool obfuscate});"
    )


def test_pin_wraps_a_long_signature_with_parameters_and_options() -> None:
    params: list[model.Param] = [{"name": f"parameterNumber{i}", "type": "string"} for i in range(3)]
    options = [model.Option(f"optionNumber{i}", "bool", default=False) for i in range(3)]
    lines = dart.pin(CORE, make_domain([]), make_fn(params=params, options=options))
    assert lines[0] == "typedef PinDemoCheck = bool Function("
    assert lines[1] == "  String parameterNumber0,"
    assert lines[3] == "  String parameterNumber2, {"
    assert lines[4] == "  bool optionNumber0,"
    assert lines[-2] == "});"


def test_pin_wraps_a_long_signature_with_options_only() -> None:
    options = [model.Option(f"optionNumber{i}", "bool", default=False) for i in range(8)]
    lines = dart.pin(CORE, make_domain([]), make_fn(params=[], options=options))
    assert lines[0] == "typedef PinDemoCheck = bool Function({"
    assert lines[1] == "  bool optionNumber0,"
    assert lines[-2] == "});"


def test_pin_wraps_a_long_signature_with_parameters_only() -> None:
    lines = dart.pin(CORE, make_domain([]), make_fn(params=strings(8)))
    assert lines[0] == "typedef PinDemoCheck = bool Function("
    assert lines[1] == "  String p0,"
    assert lines[-3] == "  String p7,"
    assert lines[-2] == ");"
    assert lines[-1] == "const PinDemoCheck pinDemoCheck = demo.check;"


def test_pin_breaks_the_typedef_after_the_equals_sign_when_the_head_is_too_wide() -> None:
    fn = make_fn(op="check" + "Long" * 12, params=[{"name": "value", "type": "string"}])
    lines = dart.pin(CORE, make_domain([]), fn)
    assert lines[:2] == [f"typedef PinDemoCheck{'Long' * 12} =", "    bool Function(String value);"]


def test_pin_breaks_a_long_const_after_the_equals_sign() -> None:
    fn = make_fn(op="checkSomethingLongerName")
    lines = dart.pin(CORE, make_domain([]), fn)
    assert lines[-2:] == [
        "const PinDemoCheckSomethingLongerName pinDemoCheckSomethingLongerName =",
        "    demo.checkSomethingLongerName;",
    ]


def test_pin_breaks_a_const_after_the_type_when_the_head_is_too_long() -> None:
    fn = make_fn(op="checkSomethingVeryLongForLine")
    lines = dart.pin(CORE, make_domain([]), fn)
    assert lines[-2:] == [
        "const PinDemoCheckSomethingVeryLongForLine",
        "pinDemoCheckSomethingVeryLongForLine = demo.checkSomethingVeryLongForLine;",
    ]


def test_pin_moves_a_typedef_too_wide_for_one_line_after_the_equals_sign() -> None:
    op = "checkSomethingVeryLongForTheTypedefHeaderLineThatOverflows"
    options = [model.Option("obfuscate", "bool", default=False)]
    lines = dart.pin(CORE, make_domain([]), make_fn(op=op, params=[], options=options))
    assert lines[0].endswith(" =")
    assert lines[1] == "    bool Function({bool obfuscate});"
    assert lines[2].startswith("const ")


def test_pin_breaks_a_signature_too_wide_even_after_the_equals_sign() -> None:
    params: list[model.Param] = [{"name": f"parameterNumber{i}", "type": "string"} for i in range(4)]
    op = "checkSomethingVeryLongForTheTypedefHeaderLineThatOverflows"
    lines = dart.pin(CORE, make_domain([]), make_fn(op=op, params=params))
    assert lines[:3] == [
        "typedef PinDemoCheckSomethingVeryLongForTheTypedefHeaderLineThatOverflows =",
        "    bool Function(",
        "      String parameterNumber0,",
    ]
    assert lines[6] == "    );"


def test_pins_area_writes_one_const_per_function_under_the_header() -> None:
    text = dart.pins_area(CORE, make_domain([make_fn()]))
    assert text.startswith(f"// {model.HEADER}\n")
    assert "const PinDemoCheck pinDemoCheck = demo.check;" in text
