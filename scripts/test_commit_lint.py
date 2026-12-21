"""Tests for commit_lint."""

import pytest
from commit_lint import problem


@pytest.mark.parametrize(
    "subject",
    [
        "feat: CPF family in TypeScript",
        "feat(rust): brasili CLI and MCP server",
        "spec-draft: contracts and interpreter",
        "spec: build findings batch 7",
        "refactor!: drop the old layout",
        "Merge branch 'p34-clean-slate' into p34-thin-slice",
    ],
)
def test_accepts(subject: str) -> None:
    assert problem(subject) is None


@pytest.mark.parametrize(
    ("subject", "why"),
    [
        ("add automatic testing workflow file", "not 'type(scope): text'"),
        ("v1.2.0-alpha.1", "not 'type(scope): text'"),
        ("feat:missing space", "not 'type(scope): text'"),
        ("Feat: capital type", "not 'type(scope): text'"),
        ("fix: trailing period.", "ends with a period"),
        ("feat: " + "x" * 100, "longer than 100"),
    ],
)
def test_rejects(subject: str, why: str) -> None:
    assert (problem(subject) or "").startswith(why)
