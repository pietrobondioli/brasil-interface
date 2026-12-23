"""Tests for the backend branches that the real spec never reaches."""

from typing import cast

import pytest

from tools.codegen import model
from tools.codegen.langs import _docs_snippets, dart, docs, rust, rust_cli, ts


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


def test_ts_keys_are_bare_only_when_identifiers() -> None:
    assert ts.object_key("CO") == "CO"
    assert ts.object_key("11") == '"11"'


def test_rust_wraps_what_does_not_fit_on_a_line() -> None:
    long = [f"&parameter_number_{i}" for i in range(8)]
    assert rust.pin(["&str"], "bool", "m::f") == ["const _: fn(&str) -> bool = m::f;"]
    assert rust.pin(long, "bool", "m::f")[:2] == ["const _: fn(", "    &parameter_number_0,"]


def test_rust_list_cells_break_one_item_per_line_when_wider_than_array_width() -> None:
    """Measured with rustfmt: an array up to 60 columns stays on one line, a wider one goes one item per line."""
    assert rust.cell_lines(["2828.90.11", "3206.41.00"], none=False) == ['&["2828.90.11", "3206.41.00"]']
    one = ["Capítulos 14, 39, 40, 44, 48, 63, 64, 65, 67, 70, 82, 90 e 96 e outros capítulos listados"]
    assert rust.cell_lines(one, none=False) == [f'&["{one[0]}"]']
    wide = ["2828.90.11", "2828.90.19", "3206.41.00", "3402.50.00", "3808.94.19"]
    assert rust.cell_lines(wide, none=False) == [
        "&[",
        *(f'            "{x}",' for x in wide),
        "        ]",
    ]


def test_rust_use_lists_break_where_rustfmt_does() -> None:
    """Measured with rustfmt: one line up to 98 columns, then wrapped; wrapped item lines stay at 99 or less."""
    fits = "use c::{" + "q" * 88 + "};"
    assert len(fits) == 98
    assert rust.use("c", ["q" * 88]) == [fits]
    assert len(rust.use("c", ["q" * 89])) == 3
    items = [
        "Error",
        "boleto",
        "cep",
        "cnh",
        "cnpj",
        "cpf",
        "currency",
        "date",
        "email",
        "ie",
        "license_plate",
        "municipality",
        "pis",
        "pix_code",
        "renavam",
        "voter_id",
    ]
    assert rust.use("brasil_interface", items) == [
        "use brasil_interface::{",
        "    Error, boleto, cep, cnh, cnpj, cpf, currency, date, email, ie, license_plate, municipality,",
        "    pis, pix_code, renavam, voter_id,",
        "};",
    ]


def test_rust_cli_command_lines_lists_every_option_when_there_are_several() -> None:
    fn = make_fn(options=[model.Option("strictMode", "bool", default=False), model.Option("format", "enum<a,b>", "a")])
    lines = rust_cli.command_lines(fn, "demo", "check", "prov")
    assert "        options: &[" in lines
    assert sum("OptionSpec {" in line for line in lines) == 3
    assert any(line.strip() == 'cli: "no-strict-mode",' for line in lines)


def test_rust_cli_refuses_a_default_the_options_struct_does_not_carry() -> None:
    with pytest.raises(SystemExit, match="option limit has a default"):
        rust_cli.option_value("demo", make_fn(), model.Option("limit", "string", "10"))


def test_rust_cli_command_lines_reject_a_generate_summary_without_test_data() -> None:
    fn = make_fn(kind="generate", returns="string", summary_en="Makes a value.")
    with pytest.raises(SystemExit, match="must say test data only"):
        rust_cli.command_lines(fn, "demo", "make", "prov")


def test_rust_cli_record_lines_skip_a_record_no_function_uses() -> None:
    domain = make_domain(
        [make_fn(kind="lookup", returns="record<Info>")],
        {"Info": {"uf": "string"}, "Unused": {"x": "string"}},
    )
    out = "\n".join(rust_cli.record_lines(domain))
    assert "Info" in out
    assert "Unused" not in out


def test_docs_namespace_needs_a_domain_placeholder_when_none_is_given(monkeypatch: pytest.MonkeyPatch) -> None:
    cfg: docs.LangNaming = {"module": "no-placeholder", "function": "f", "predicate": "p"}
    monkeypatch.setitem(docs.NAMING["languages"], "java", cfg)
    with pytest.raises(SystemExit, match="does not end in"):
        docs.namespace("java", "cpf")


def test_docs_use_the_name_of_a_domain_that_clashes() -> None:
    assert [docs.namespace(lang, "date") for lang in ("java", "ruby", "csharp", "go")] == [
        "BrDate",
        "BrDate",
        "BrDate",
        "date",
    ]


def test_docs_snippet_helpers_cover_fallback_branches() -> None:
    cpf_fn = make_fn(op="custom")
    cpf_fn.id = "cpf.custom"
    cpf_fn.domain = "cpf"
    fallback_case: model.Case = {
        "id": "cpf.custom.0001",
        "fn": "cpf.custom",
        "args": ["00000000191"],
        "expect": {"returns": True},
        "source": {"kind": "derived"},
    }
    assert _docs_snippets.pick_sample_case(cpf_fn, [fallback_case]) == fallback_case
    assert _docs_snippets.fmt_scalar(None, "python") == "None"
    assert _docs_snippets.fmt_scalar("x" * 60, "ts").endswith('..."')


def test_rust_cli_bool_option_defaulting_true_reads_flag_or() -> None:
    lines = rust_cli.option_value("demo", make_fn(), model.Option("checkDigit", "bool", default=True))
    assert lines == ['let check_digit = request.flag_or("checkDigit", true)?;']


def test_table_lines_split_a_long_cell_into_adjacent_literals() -> None:
    long = "Compra para industrialização de mercadoria recebida anteriormente em consignação industrial."
    table = model.RowTable("demo.R1", ["code", "name"], [["1", long]], large=False)
    lines = dart.table_lines(make_domain([]), "codes", table)
    assert "    'Compra para industrialização de mercadoria recebida anteriormente em '" in lines
    assert "        'consignação industrial.'," in lines


def test_ts_writes_one_registry_and_pins_file_per_domain() -> None:
    """Two pull requests that add different domains touch different files, and one line each in the index."""
    a, b = make_domain([make_fn()]), make_domain([make_fn()])
    a.id, b.id = "beta", "alpha"
    files = ts.render([b, a])
    root = "packages/ts/src/generated"
    assert {f"{root}/registry/alpha.ts", f"{root}/registry/beta.ts", f"{root}/pins/beta.ts"} <= files.keys()
    index = files[f"{root}/registry.ts"].splitlines()
    assert [x for x in index if x.startswith("  ...")] == ["  ...alpha,", "  ...beta,"]
    assert f"{root}/pins.ts" not in files


def test_rust_writes_one_pins_file_per_area_and_one_index_line_each() -> None:
    """Two pull requests that add different areas touch different files, and one `mod` line each in the index."""
    a, b = make_domain([make_fn()]), make_domain([make_fn()])
    a.id, b.id = "beta", "alpha"
    files = rust.render([b, a])
    areas = "packages/rust/conformance/src/generated"
    assert {f"{areas}/alpha.rs", f"{areas}/beta.rs"} <= files.keys()
    index = files[rust.OUT].splitlines()
    assert [x for x in index if x.startswith("mod ")] == ["mod alpha;", "mod beta;"]
    assert "use brasil_interface::alpha;" in files[f"{areas}/alpha.rs"].splitlines()


def test_rust_cli_writes_one_file_per_area_and_one_index_line_each() -> None:
    """Two pull requests that add different areas touch different files, and one line each in the index."""
    a, b = make_domain([make_fn()]), make_domain([make_fn()])
    a.id, b.id = "beta", "alpha"
    index = rust_cli.index_file([b, a]).splitlines()
    assert [x for x in index if x.startswith("mod ")] == ["mod alpha;", "mod beta;"]
    joins = [x for x in index if x.startswith("    alpha::")]
    assert joins == ["    alpha::DOMAINS,", "    alpha::COMMANDS,", "    alpha::MCP_MEMBERS,"]
    assert "use brasil_interface::beta;" in rust_cli.area_file([a], []).splitlines()


def test_docs_java_snippet_nests_client_options_of_a_call_with_its_own_option() -> None:
    params: list[model.Param] = [{"name": "value", "type": "string"}]
    provider = model.Option("provider", "enum<viaCep,brasilApi>", "viaCep")
    base = model.Option("baseUrl", "string", "https://example.test")
    contract: dict[str, object] = {
        "title": {"en": "Demo"},
        "summary": {"en": "Demo."},
        "rules": [],
        "functions": {},
        "cases": [],
    }
    domain = model.Domain("cep", cast("model.Contract", contract), [], {}, split="apis")

    def fn(options: list[model.Option]) -> model.Function:
        return model.Function(
            id="cep.getAddressInfo",
            domain="cep",
            op="getAddressInfo",
            kind="network",
            params=params,
            options=options,
            returns="bool",
            errors=[],
            summary={"en": "x"},
            rules=[],
            provenance="official",
            mcp_tool="lookup",
        )

    both = docs.option_args("java", domain, fn([provider, base]))
    client = "ClientOptions.builder().baseUrl(…).build()"
    assert both == f"GetAddressInfoOptions.builder().provider(…).clientOptions({client}).build()"
    assert docs.option_args("java", domain, fn([provider])) == "GetAddressInfoOptions.builder().provider(…).build()"
