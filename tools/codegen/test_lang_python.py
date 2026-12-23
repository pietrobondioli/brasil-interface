"""Tests for the Python backend: every branch of langs/python.py, and the exact text it writes."""

import json
from dataclasses import replace
from pathlib import Path

import pytest

from tools.codegen import model
from tools.codegen.langs import python


def make_fn(
    params: list[model.Param] | None = None,
    options: list[model.Option] | None = None,
    returns: str = "bool",
) -> model.Function:
    """Return function demo.check; one string parameter unless `params` is given."""
    return model.Function(
        id="demo.check",
        domain="demo",
        op="check",
        kind="predicate",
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
    functions: list[model.Function],
    data: dict[str, model.DataTable] | None = None,
    *,
    network: bool = False,
) -> model.Domain:
    """Return domain demo with the given functions and data tables. `network` makes it an apis domain."""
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
    return model.Domain("demo", contract, functions, {})


def test_py_type_maps_scalars_lists_optionals_and_records() -> None:
    domain = make_domain([])
    assert python.py_type(domain, "string") == "str"
    assert python.py_type(domain, "list<string>") == "list[str]"
    assert python.py_type(domain, "optional<int>") == "int | None"
    assert python.py_type(domain, "record<Info>") == "demo.Info"


def test_py_type_rejects_a_type_with_no_python_form() -> None:
    with pytest.raises(SystemExit, match=r"no Python type for blob in demo"):
        python.py_type(make_domain([]), "blob")


def test_static_type_and_default_of_each_kind_of_option() -> None:
    flag = model.Option("obfuscate", "bool", default=False)
    mode = model.Option("mode", "enum<permissive,strict>", "permissive")
    limit = model.Option("limit", "int", 5)
    name = model.Option("name", "string", None)
    assert python.static_type(flag) == "bool"
    assert python.static_type(mode) == 'Literal["permissive", "strict"]'
    assert python.static_type(limit) == "float"
    assert python.static_type(name) == "str | None"
    assert python.default(flag) == "False"
    assert python.default(mode) == '"permissive"'
    assert python.default(limit) == "5"
    assert python.default(name) == "None"


def test_argument_reads_a_record_from_its_json_object() -> None:
    domain, check = make_domain([]), make_fn()
    assert python.argument(domain, check, {"name": "value", "type": "string"}, 0) == "a[0]"
    info: model.Param = {"name": "info", "type": "record<Info>"}
    assert python.argument(domain, check, info, 1) == 'record("demo.check", demo.Info, a[1])'


def test_entry_calls_the_function_with_its_params_and_options() -> None:
    domain = make_domain([])
    flag = model.Option("obfuscate", "bool", default=False)
    assert python.entry(domain, make_fn(options=[flag])) == [
        '    "demo.check": (',
        "        lambda a, o: demo.check(a[0], **o),",
        "        1,",
        '        ("obfuscate",),',
        "    ),",
    ]
    two = [model.Option("first", "bool", default=False), model.Option("second", "bool", default=True)]
    assert python.entry(domain, make_fn(params=[], options=two))[1:4] == [
        "        lambda _a, o: demo.check(**o),",
        "        0,",
        '        ("first", "second"),',
    ]
    assert python.entry(domain, make_fn(params=[]))[1] == "        lambda _a, _o: demo.check(),"


def test_registry_area_imports_the_package_and_the_record_helper_when_needed() -> None:
    record_fn = make_fn(params=[{"name": "info", "type": "record<Info>"}])
    out = python.registry_area(make_domain([record_fn]))
    assert "from brasil_interface import demo\n" in out
    assert "from brasil_interface._json import record\n" in out
    plain = python.registry_area(make_domain([make_fn()]))
    assert "_json import record" not in plain
    network = python.registry_area(make_domain([make_fn()], network=True))
    assert "from brasil_interface_apis import demo\n" in network


def test_registry_index_joins_one_line_per_area_and_adds_no_entries() -> None:
    index = python.registry("brasil_interface", [make_domain([make_fn()])])
    assert "_registry_demo.ENTRIES.items()" in index
    assert "demo.check" not in index


def test_pin_puts_options_after_a_positional_marker() -> None:
    fn = make_fn(options=[model.Option("obfuscate", "bool", default=False)])
    lines = python.pin(make_domain([]), fn)
    assert lines[0] == "class PinDemoCheck(Protocol):"
    assert "    def __call__(self, value: str, /, *, obfuscate: bool = False) -> bool:" in lines
    assert lines[8] == "pin_demo_check: PinDemoCheck = demo.check"


def test_pin_wraps_a_long_assignment_in_parentheses() -> None:
    op = "a_very_long_operation_name_for_the_pin_test"
    fn = replace(make_fn(params=[], returns="string"), id=f"demo.{op}", op=op)
    text = "\n".join(python.pin(make_domain([]), fn))
    assert f"pin_demo_{op}: PinDemo" in text
    assert f" = (\n    demo.{op}\n)\n" in text


def test_pin_without_parameters_has_only_self() -> None:
    lines = python.pin(make_domain([]), make_fn(params=[], returns="string"))
    assert "    def __call__(self) -> str:" in lines


def test_pin_wraps_a_signature_longer_than_a_line() -> None:
    options = [
        model.Option("first_option_with_a_long_name", "bool", default=False),
        model.Option("second_option_with_a_long_name", "bool", default=False),
        model.Option("third_option", "enum<a,b>", "a"),
    ]
    text = "\n".join(python.pin(make_domain([]), make_fn(options=options, returns="string")))
    assert "    def __call__(\n        self,\n        value: str,\n        /,\n        *,\n" in text
    assert "\n    ) -> str:\n" in text


def test_pins_imports_literal_only_when_an_option_is_an_enum() -> None:
    enum = model.Option("mode", "enum<a,b>", "a")
    with_enum = python.pins(make_domain([make_fn(options=[enum])]))
    assert "from typing import Literal, Protocol\n" in with_enum
    plain = python.pins(make_domain([make_fn()]))
    assert "from typing import Protocol\n" in plain


def test_literal_is_python_source_for_a_cell() -> None:
    assert python.literal(None) == "None"
    assert python.literal("é") == '"é"'
    assert python.literal("a \u2013 b") == '"a \\u2013 b"'


def test_key_table_is_a_dict_read_by_key() -> None:
    table = model.KeyTable("demo.R1", {"01": "SP", "02": "MG"})
    assert python.key_table("DEMO_UF", table) == [
        "# demo.R1",
        "DEMO_UF = {",
        '    "01": "SP",',
        '    "02": "MG",',
        "}",
        "",
    ]


def test_row_table_makes_absent_cells_optional() -> None:
    table = model.RowTable("demo.R2", ["code", "name"], [["01", None], ["02", "x"]], large=False)
    lines = python.row_table("DEMO_UF", "DemoUfRow", table)
    assert "    code: str" in lines
    assert "    name: str | None" in lines
    assert "DEMO_UF: Final[tuple[DemoUfRow, ...]] = (" in lines
    assert '    DemoUfRow("02", "x"),' in lines
    assert lines[-2] == ")"


def test_row_table_wraps_a_long_row() -> None:
    table = model.RowTable("demo.R2", ["code", "name"], [["01", "x" * 90]], large=False)
    lines = python.row_table("DEMO_UF", "DemoUfRow", table)
    assert "    DemoUfRow(" in lines
    assert '        "01",' in lines
    assert "    )," in lines


def test_row_table_splits_a_cell_too_long_for_its_line_at_spaces() -> None:
    text = "palavra " * 30 + "fim."
    table = model.RowTable("demo.R2", ["code", "name"], [["01", text]], large=False)
    lines = python.row_table("DEMO_UF", "DemoUfRow", table)
    start = lines.index("        (")
    pieces = [line.strip() for line in lines[start + 1 : lines.index("        ),", start)]]
    assert all(len(line) <= 100 for line in lines)
    assert "".join(json.loads(piece) for piece in pieces) == text


def test_data_file_imports_named_tuple_only_when_a_row_table_needs_it() -> None:
    assert "from typing import Final, NamedTuple" in python.data_file(["class X(NamedTuple):"])
    assert "from typing" not in python.data_file(["X = {}"])


def test_data_writes_small_tables_to_one_module_and_large_ones_to_their_own(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    data_dir = tmp_path / "spec" / "data"
    data_dir.mkdir(parents=True)
    big = {"rule": "demo.R9", "columns": ["code", "source"], "rows": [["1", "src"]]}
    (data_dir / "big.json").write_text(json.dumps(big))
    monkeypatch.setattr(model, "ROOT", tmp_path)
    domain = make_domain(
        [],
        data={
            "uf": {"rule": "demo.R1", "values": {"01": "SP"}},
            "small": {"rule": "demo.R2", "columns": ["code"], "rows": [["1"]]},
            "big": {"rule": "demo.R9", "table": "data.big"},
        },
    )
    out = python.data([domain])
    assert sorted(out) == ["_data.py", "_data_demo_big.py"]
    assert 'DEMO_UF = {\n    "01": "SP",\n}' in out["_data.py"]
    assert "DEMO_SMALL: Final[tuple[DemoSmallRow, ...]] = (" in out["_data.py"]
    assert "DEMO_BIG: Final[tuple[DemoBigRow, ...]] = (" in out["_data_demo_big.py"]
    assert "source" not in out["_data_demo_big.py"]


def test_render_writes_each_package_to_its_own_modules() -> None:
    core = make_domain([make_fn()], data={"uf": {"rule": "demo.R1", "values": {"01": "SP"}}})
    apis = make_domain([make_fn()], network=True)
    assert sorted(python.render([core, apis])) == [
        "packages/python/apis/src/brasil_interface_apis/_pins_demo.py",
        "packages/python/apis/src/brasil_interface_apis/_registry.py",
        "packages/python/apis/src/brasil_interface_apis/_registry_demo.py",
        "packages/python/src/brasil_interface/_data.py",
        "packages/python/src/brasil_interface/_pins_demo.py",
        "packages/python/src/brasil_interface/_registry.py",
        "packages/python/src/brasil_interface/_registry_demo.py",
    ]


def test_two_domains_give_two_area_files_and_one_index_line_each() -> None:
    alpha = make_domain([make_fn()])
    beta = make_domain([make_fn()])
    alpha.id, beta.id = "alpha", "beta"
    files = python.render([alpha, beta])
    core = "packages/python/src/brasil_interface/"
    assert f"{core}_registry_alpha.py" in files
    assert f"{core}_registry_beta.py" in files
    assert f"{core}_pins_alpha.py" in files
    assert f"{core}_pins_beta.py" in files
    index = files[f"{core}_registry.py"].splitlines()
    assert [line.strip() for line in index if ".ENTRIES.items()" in line] == [
        "**{k: Entry(*v) for k, v in _registry_alpha.ENTRIES.items()},",
        "**{k: Entry(*v) for k, v in _registry_beta.ENTRIES.items()},",
    ]
