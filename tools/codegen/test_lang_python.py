"""Tests for the Python backend: the branches the real spec does not reach, and its exact output."""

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
) -> model.Domain:
    """Return domain demo with the given functions and contract data tables."""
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


def test_returns_maps_scalars_and_records() -> None:
    domain = make_domain([])
    assert python.returns(domain, make_fn(returns="string")) == "str"
    assert python.returns(domain, make_fn(returns="bool")) == "bool"
    assert python.returns(domain, make_fn(returns="record<Info>")) == "demo.Info"


def test_returns_rejects_a_type_with_no_python_form() -> None:
    with pytest.raises(SystemExit, match=r"no Python type for blob in demo\.check"):
        python.returns(make_domain([]), make_fn(returns="blob"))


def test_option_types_at_runtime_and_in_signatures() -> None:
    flag = model.Option("obfuscate", "bool", default=False)
    mode = model.Option("mode", "enum<permissive,strict>", "permissive")
    assert python.runtime_type(flag) == "bool"
    assert python.runtime_type(mode) == "str"
    assert python.static_type(flag) == "bool"
    assert python.static_type(mode) == 'Literal["permissive", "strict"]'


def test_call_passes_params_and_options_or_takes_none() -> None:
    domain = make_domain([])
    with_options = make_fn(options=[model.Option("obfuscate", "bool", default=False)])
    assert python.call(domain, with_options) == "lambda a, o: demo.check(a[0], **o)"
    assert python.call(domain, make_fn(params=[])) == "lambda _a, _o: demo.check()"


def test_registry_lists_each_function_with_its_option_types() -> None:
    fn = make_fn(options=[model.Option("obfuscate", "bool", default=False)])
    out = python.registry([make_domain([fn])])
    assert "from brasil_interface import demo" in out
    assert '    "demo.check": Entry(lambda a, o: demo.check(a[0], **o), {"obfuscate": bool}),' in out


def test_pin_puts_options_after_a_positional_marker() -> None:
    fn = make_fn(options=[model.Option("obfuscate", "bool", default=False)])
    lines = python.pin(make_domain([]), fn)
    assert lines[0] == "class PinDemoCheck(Protocol):"
    assert "    def __call__(self, value: str, /, *, obfuscate: bool = False) -> bool:" in lines
    assert lines[8] == "pin_demo_check: PinDemoCheck = demo.check"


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


def test_default_is_python_source() -> None:
    assert python.default(model.Option("flag", "bool", default=True)) == "True"
    assert python.default(model.Option("mode", "enum<a,b>", "a")) == '"a"'


def test_data_tables_become_module_dicts() -> None:
    table: model.DataTable = {"rule": "demo.R1", "values": {"01": "SP", "02": "MG"}}
    out = python.data([make_domain([], data={"uf": table})])
    assert '# demo.R1\nDEMO_UF = {\n    "01": "SP",\n    "02": "MG",\n}\n' in out


def test_render_writes_the_three_generated_modules() -> None:
    paths = sorted(python.render([make_domain([make_fn()])]))
    assert paths == [
        f"{python.OUT}/_data.py",
        f"{python.OUT}/_pins.py",
        f"{python.OUT}/_registry.py",
    ]
