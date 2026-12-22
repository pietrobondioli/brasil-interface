"""Tests for the provenance of a function whose rules are our conventions (DEC-150)."""

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

CATALOG = Path(__file__).resolve().parent.parent / "spec/tools/catalog.py"


def load_catalog() -> ModuleType:
    spec = importlib.util.spec_from_file_location("catalog", CATALOG)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


catalog = load_catalog()


@pytest.mark.parametrize(
    ("rows", "want"),
    [
        ([("text.R1", {"capitalize"}, "convention", "-")], ("convention", None)),
        (
            [("text.R1", {"capitalize"}, "convention", "-"), ("text.R2", {"capitalize"}, "convention", "-")],
            ("convention", None),
        ),
        (
            [("text.R1", {"capitalize"}, "convention", "-"), ("text.R2", {"capitalize"}, "consensus", "cited")],
            ("consensus", "cited"),
        ),
        ([("text.R1", {"removeAccents"}, "convention", "-")], ("none", None)),
        ([], ("none", None)),
    ],
)
def test_a_helper_with_only_our_rules_is_convention(
    rows: list[tuple[str, set[str], str, str]], want: tuple[str, str | None]
) -> None:
    assert catalog.computed(rows, "capitalize") == want
