"""Tests for the model: which functions load, and the data they carry."""

import json
from pathlib import Path

import pytest

from tools.codegen import model

CONTRACT_FN = {
    "kind": "predicate",
    "summary": {"pt-BR": "Confere.", "en": "Checks."},
    "params": [{"name": "value", "type": "string"}],
    "returns": {"type": "bool"},
    "rules": [],
    "errors": [],
    "options": [{"name": "strict", "type": "bool", "default": False}],
}
NET_FN = {
    "kind": "network",
    "summary": {"pt-BR": "Busca.", "en": "Looks up."},
    "params": [{"name": "code", "type": "string"}],
    "returns": {"type": "record<Address>"},
    "rules": [],
    "errors": [],
}
CASES = [
    {"id": "b", "fn": "demo.check", "args": ["x"], "expect": {"returns": True}, "source": {"kind": "test"}},
    {"id": "a", "fn": "demo.check", "args": ["y"], "expect": {"returns": False}, "source": {"kind": "test"}},
]


def fake_spec(
    root: Path,
    catalog_fns: list[dict[str, object]],
    contract_fns: dict[str, object],
    types: dict[str, object] | None = None,
) -> None:
    """Write a one-domain spec tree under root."""
    (root / "spec/catalog/functions").mkdir(parents=True)
    (root / "spec/catalog/functions/demo.json").write_text(json.dumps(catalog_fns))
    domain = root / "spec/domains/demo"
    domain.mkdir(parents=True)
    contract = {
        "title": {"en": "Demo"},
        "summary": {"en": "Demo."},
        "rules": [],
        "types": types or {},
        "functions": contract_fns,
        "cases": CASES,
    }
    (domain / "contract.json").write_text(json.dumps(contract))


def point_model_at(monkeypatch: pytest.MonkeyPatch, root: Path) -> None:
    """Read the spec from root."""
    monkeypatch.setattr(model, "ROOT", root)


def test_load_keeps_only_shipped_documented_functions(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake_spec(
        tmp_path,
        [
            {"id": "demo.check", "kind": "predicate", "status": "ship", "doc": "written", "provenance": "official"},
            {"id": "demo.later", "kind": "predicate", "status": "ship", "doc": "pending", "provenance": "unverified"},
        ],
        {"check": CONTRACT_FN, "later": CONTRACT_FN},
    )
    point_model_at(monkeypatch, tmp_path)
    [domain] = model.load()
    assert [f.id for f in domain.functions] == ["demo.check"]
    fn = domain.functions[0]
    assert fn.mcp_tool == "validate"
    assert fn.returns == "bool"
    assert [o.name for o in fn.options] == ["strict"]


def test_load_rejects_a_contract_and_catalog_kind_mismatch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake_spec(
        tmp_path,
        [{"id": "demo.check", "kind": "format", "status": "ship", "doc": "written", "provenance": "official"}],
        {"check": CONTRACT_FN},
    )
    point_model_at(monkeypatch, tmp_path)
    with pytest.raises(SystemExit, match="contract kind predicate != catalog kind format"):
        model.load()


def test_load_rejects_a_written_function_without_a_contract(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    row = {"kind": "predicate", "status": "ship", "doc": "written", "provenance": "official"}
    fake_spec(tmp_path, [{"id": "demo.check", **row}, {"id": "other.isValid", **row}], {"check": CONTRACT_FN})
    point_model_at(monkeypatch, tmp_path)
    with pytest.raises(SystemExit, match=r"in no contract: other\.isValid"):
        model.load()


def test_a_domain_spanning_core_and_apis_is_one_domain_per_package(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    row = {"status": "ship", "doc": "written", "provenance": "official"}
    fake_spec(
        tmp_path,
        [{"id": "demo.check", "kind": "predicate", **row}, {"id": "demo.fetch", "kind": "network", **row}],
        {"check": CONTRACT_FN, "fetch": NET_FN},
        types={"Address": {"uf": "string"}, "Unused": {"x": "string"}},
    )
    point_model_at(monkeypatch, tmp_path)
    by_package = {d.package: d for d in model.load()}
    core, apis = by_package["core"], by_package["apis"]
    assert len(by_package) == 2
    assert (core.case_file, apis.case_file) == ("demo.core", "demo.apis")
    assert [f.id for f in core.functions] == ["demo.check"]
    assert [f.id for f in apis.functions] == ["demo.fetch"]
    assert core.types == {}
    assert apis.types == {"Address": {"uf": "string"}}


def test_a_split_domain_gives_its_data_tables_to_the_core_half(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    row = {"status": "ship", "doc": "written", "provenance": "official"}
    fake_spec(
        tmp_path,
        [{"id": "demo.check", "kind": "predicate", **row}, {"id": "demo.fetch", "kind": "network", **row}],
        {"check": CONTRACT_FN, "fetch": NET_FN},
    )
    contract_path = tmp_path / "spec/domains/demo/contract.json"
    contract = json.loads(contract_path.read_text())
    contract["data"] = {"table": {"rule": "demo.R1", "values": ["a"]}}
    contract_path.write_text(json.dumps(contract))
    point_model_at(monkeypatch, tmp_path)
    halves = {dom.split: dom for dom in model.load()}
    assert list(halves["core"].tables) == ["table"]
    assert halves["apis"].tables == {}


def test_cases_come_sorted_by_id(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake_spec(tmp_path, [], {})
    point_model_at(monkeypatch, tmp_path)
    assert [c["id"] for c in model.cases("demo")] == ["a", "b"]


def test_enum_values_split_only_for_enums() -> None:
    assert model.Option("format", "enum<a,b>", "a").enum_values == ["a", "b"]
    assert model.Option("strict", "bool", default=False).enum_values == []


def test_fields_name_the_columns_of_a_table_file() -> None:
    """A table keeps its file header and names its record fields (DEC-203)."""
    raw: model.DataTable = {
        "rule": "demo.R3",
        "columns": ["CODIGO", "TITULO"],
        "rows": [["010105", "Oficial"]],
        "fields": ["code", "title"],
    }
    table = model.read_table(raw)
    assert isinstance(table, model.RowTable)
    assert table.columns == ["code", "title"]
    assert table.rows == [["010105", "Oficial"]]


def test_cell_text_joins_a_list_with_semicolons_and_refuses_a_separator() -> None:
    assert model.cell_text(["3815.12.10", "3815.12.90"]) == "3815.12.10;3815.12.90"
    assert model.cell_text([]) == ""
    assert model.cell_text(None) == ""
    with pytest.raises(SystemExit, match="cannot join"):
        model.cell_text(["a;b"])
