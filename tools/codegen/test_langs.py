"""Tests for the backend branches that the real spec never reaches."""

import pytest

from tools.codegen import model
from tools.codegen.langs import docs, rust, rust_cli, ts


def make_fn(
    op: str = "check",
    kind: str = "predicate",
    options: list[model.Option] | None = None,
    returns: str = "bool",
    summary_en: str = "Checks.",
) -> model.Function:
    """Return a function with one string parameter."""
    return model.Function(
        id=f"demo.{op}",
        domain="demo",
        op=op,
        kind=kind,
        params=[{"name": "value", "type": "string"}],
        options=options or [],
        returns=returns,
        errors=[],
        summary={"en": summary_en, "pt-BR": summary_en},
        rules=[],
        provenance="official",
        mcp_tool="validate",
    )


def make_domain(functions: list[model.Function], types: dict[str, dict[str, str]] | None = None) -> model.Domain:
    """Return a domain with the given functions and record types."""
    contract: model.Contract = {
        "title": {"en": "Demo"},
        "summary": {"en": "Demo."},
        "rules": [],
        "functions": {},
        "cases": [],
    }
    return model.Domain("demo", contract, functions, types or {})


def test_ts_type_rejects_an_unknown_type() -> None:
    with pytest.raises(SystemExit, match="no TypeScript type for blob in demo"):
        ts.ts_type("blob", make_domain([]))


def test_rust_option_lines_reject_a_type_with_no_rust_form() -> None:
    fn = make_fn(options=[model.Option("count", "int", 1)])
    with pytest.raises(SystemExit, match="has no rust form"):
        rust.option_lines("demo", fn)


def test_rust_signature_wraps_one_parameter_per_line_when_too_long() -> None:
    params = [f"parameter_number_{i}: &str" for i in range(8)]
    lines = rust.signature("dispatch_demo", params, 0)
    assert lines[0] == "fn dispatch_demo("
    assert lines[1] == "    parameter_number_0: &str,"
    assert lines[-1] == ") -> Result<Value, String> {"


def test_rust_record_fns_skip_a_record_no_function_returns() -> None:
    domain = make_domain(
        [make_fn(kind="lookup", returns="record<Info>")],
        {"Info": {"uf": "string"}, "Unused": {"x": "string"}},
    )
    out = "\n".join(rust.record_fns(domain))
    assert "fn info_json" in out
    assert "unused_json" not in out


def test_rust_cli_command_lines_lists_every_option_when_there_are_several() -> None:
    fn = make_fn(options=[model.Option("strictMode", "bool", default=False), model.Option("format", "enum<a,b>", "a")])
    lines = rust_cli.command_lines(fn, "demo", "check", "prov")
    assert "        options: &[" in lines
    assert sum("OptionSpec {" in line for line in lines) == 2


def test_rust_cli_command_lines_reject_a_generate_summary_without_test_data() -> None:
    fn = make_fn(kind="generate", returns="string", summary_en="Makes a value.")
    with pytest.raises(SystemExit, match="must say test data only"):
        rust_cli.command_lines(fn, "demo", "make", "prov")


def test_rust_cli_record_lines_skip_a_record_no_function_returns() -> None:
    domain = make_domain(
        [make_fn(kind="lookup", returns="record<Info>")],
        {"Info": {"uf": "string"}, "Unused": {"x": "string"}},
    )
    out = "\n".join(rust_cli.record_lines(domain))
    assert "fn info_json" in out
    assert "unused_json" not in out


def test_docs_namespace_needs_a_domain_placeholder_when_none_is_given() -> None:
    cfg: docs.LangNaming = {"module": "no-placeholder", "function": "f", "predicate": "p", "options": "o"}
    with pytest.raises(SystemExit, match="does not end in"):
        docs.namespace(cfg, "cpf")
