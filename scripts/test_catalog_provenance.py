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
        ([("text.R1", {"capitalize"}, "convention", "-", False)], ("convention", None)),
        (
            [
                ("text.R1", {"capitalize"}, "convention", "-", False),
                ("text.R2", {"capitalize"}, "convention", "-", False),
            ],
            ("convention", None),
        ),
        (
            [
                ("text.R1", {"capitalize"}, "convention", "-", False),
                ("text.R2", {"capitalize"}, "consensus", "cited", True),
            ],
            ("consensus", "cited"),
        ),
        # A convention rule that cites a source is not a pure convention (C-PROV-1).
        ([("text.R1", {"capitalize"}, "convention", "-", True)], ("none", None)),
        ([("text.R1", {"removeAccents"}, "convention", "-", False)], ("none", None)),
        ([], ("none", None)),
    ],
)
def test_a_helper_with_only_our_rules_is_convention(
    rows: list[tuple[str, set[str], str, str, bool]], want: tuple[str, str | None]
) -> None:
    assert catalog.computed(rows, "capitalize") == want
