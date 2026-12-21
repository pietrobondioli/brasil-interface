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
    ],
)
def test_accepts(subject: str) -> None:
    assert problem(subject) is None


def test_only_a_real_merge_may_be_named_merge() -> None:
    subject = "Merge branch 'p34-clean-slate' into p34-thin-slice"
    assert problem(subject, merge=True) is None
    assert (problem(subject) or "").startswith("not 'type(scope): text'")
    assert (problem("no type", merge=True) or "").startswith("not 'type(scope): text'")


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
