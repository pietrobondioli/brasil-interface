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
        ([("text.R1", {"capitalize"}, "convention", "-", ())], ("convention", None)),
        (
            [
                ("text.R1", {"capitalize"}, "convention", "-", ()),
                ("text.R2", {"capitalize"}, "convention", "-", ()),
            ],
            ("convention", None),
        ),
        (
            [
                ("text.R1", {"capitalize"}, "convention", "-", ()),
                ("text.R2", {"capitalize"}, "consensus", "cited", ()),
            ],
            ("consensus", "cited"),
        ),
        ([("text.R1", {"removeAccents"}, "convention", "-", ())], ("none", None)),
        ([], ("none", None)),
    ],
)
def test_a_helper_with_only_our_rules_is_convention(
    rows: list[tuple[str, set[str], str, str, tuple[str, ...]]], want: tuple[str, str | None]
) -> None:
    assert catalog.computed(rows, "capitalize") == want


@pytest.mark.parametrize(
    "cell",
    [
        "C-NORM-10, DEC-77, DEC-136",
        "C-SIG-1",
        "C-NORM-10; `text.capitalize`, `number.convertToWords`",
    ],
)
def test_a_convention_basis_of_ids_and_function_names_is_allowed(cell: str) -> None:
    assert catalog.outside_cites(cell) == ()


@pytest.mark.parametrize(
    "cell",
    [
        "C-NORM-10.",  # a trailing period
        "C-NORM-10-extra",  # a hyphenated suffix that is not an id
        "C-NORM-10 (DEC-77)",  # extra words in parentheses
        "C-NORM-10, DEC-77 for the pairs",  # extra prose
        "`foo-bar-baz`",  # an id that is not in sources.json and not a function
        "bcb-manual-dict",  # a sources.json id, unbacked
        "`bcb-manual-dict` (e-mail row)",  # a backticked id with extra words
        "R3 of this doc",  # plain prose
        "C-NORM-10,",  # an empty item
    ],
)
def test_a_convention_basis_with_anything_else_is_refused(cell: str) -> None:
    assert catalog.outside_cites(cell) != ()


def test_a_helper_whose_convention_basis_is_refused_is_none() -> None:
    rows = [("text.R1", {"capitalize"}, "convention", "-", ("`bcb-manual-dict` (e-mail row)",))]
    assert catalog.computed(rows, "capitalize") == ("none", None)
