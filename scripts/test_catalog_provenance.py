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


NAMES = {"capitalize", "text.capitalize"}
SOURCES = {"bcb-manual-dict", "unicode-uax15"}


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
        "C-NORM-10 (DEC-77) for the pairs; DEC-136; `C-PROV-1`; `DEC-77`",
        "`capitalize` maps the first code point; `text.capitalize`",
        "R3 of this doc",
    ],
)
def test_a_convention_row_may_cite_c_dec_ids_and_function_names(cell: str) -> None:
    assert catalog.outside_cites(cell, NAMES, SOURCES) == ()


@pytest.mark.parametrize(
    "cell",
    [
        "`bcb-manual-dict` (e-mail row)",  # a sources.json id with extra words
        "`unicode-uax15 section 1.2`",  # a backticked token that is not an id
        "`foo-bar-baz`",  # an id that is not in sources.json
        "bcb-manual-dict",  # an unbacked sources.json id
    ],
)
def test_a_convention_row_citing_anything_else_is_refused(cell: str) -> None:
    assert catalog.outside_cites(cell, NAMES, SOURCES) != ()


def test_a_helper_whose_convention_row_cites_a_source_is_none() -> None:
    rows = [("text.R1", {"capitalize"}, "convention", "-", ("`bcb-manual-dict` (e-mail row)",))]
    assert catalog.computed(rows, "capitalize") == ("none", None)
