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
CASES = [
    {"id": "b", "fn": "demo.check", "args": ["x"], "expect": {"returns": True}, "source": {"kind": "test"}},
    {"id": "a", "fn": "demo.check", "args": ["y"], "expect": {"returns": False}, "source": {"kind": "test"}},
]


def fake_spec(root: Path, catalog_fns: list[dict[str, object]], contract_fns: dict[str, object]) -> None:
    """Write a one-domain spec tree under root."""
    (root / "spec/catalog/functions").mkdir(parents=True)
    (root / "spec/catalog/functions/demo.json").write_text(json.dumps(catalog_fns))
    domain = root / "spec/domains/demo"
    domain.mkdir(parents=True)
    contract = {
        "title": {"en": "Demo"},
        "summary": {"en": "Demo."},
        "rules": [],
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


def test_cases_come_sorted_by_id(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake_spec(tmp_path, [], {})
    point_model_at(monkeypatch, tmp_path)
    assert [c["id"] for c in model.cases("demo")] == ["a", "b"]


def test_enum_values_split_only_for_enums() -> None:
    assert model.Option("format", "enum<a,b>", "a").enum_values == ["a", "b"]
    assert model.Option("strict", "bool", default=False).enum_values == []
