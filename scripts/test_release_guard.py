"""Tests that the release guard refuses every release while a publish guard is on or the id is not allowed."""

import json
import shutil
from pathlib import Path

import pytest
from release_guard import PACKAGES, ReleaseError, check

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def tree(tmp_path: Path) -> Path:
    """Return a copy of the manifests the guard reads, with nothing allowed yet."""
    for pkg in PACKAGES.values():
        if pkg.guard_file is not None:
            target = tmp_path / pkg.guard_file
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / pkg.guard_file, target)
    (tmp_path / "release").mkdir()
    shutil.copy(ROOT / "release/allowed.json", tmp_path / "release/allowed.json")
    return tmp_path


def allow(root: Path, *ids: str) -> None:
    (root / "release/allowed.json").write_text(json.dumps(list(ids)), encoding="utf-8")


def strip_guard(root: Path, pkg_id: str) -> None:
    """Remove the publish guard of one package, the way a release PR does."""
    pkg = PACKAGES[pkg_id]
    assert pkg.guard_file is not None
    path = root / pkg.guard_file
    path.write_text(path.read_text(encoding="utf-8").replace(pkg.guard_text, "X"), encoding="utf-8")


def test_the_repo_as_it_is_refuses_every_guarded_package() -> None:
    for pkg_id, pkg in PACKAGES.items():
        if pkg.guard_file is None:
            continue
        with pytest.raises(ReleaseError):
            check(f"{pkg_id}-v0.1.0", ROOT)


def test_an_allowed_package_with_its_guard_on_is_refused(tree: Path) -> None:
    allow(tree, "ts")
    with pytest.raises(ReleaseError, match="still holds the publish guard"):
        check("ts-v0.1.0", tree)


def test_a_guard_off_but_not_allowed_is_refused(tree: Path) -> None:
    strip_guard(tree, "ts")
    with pytest.raises(ReleaseError, match=r"not in release/allowed\.json"):
        check("ts-v0.1.0", tree)


def test_an_allowed_package_with_its_guard_off_is_released(tree: Path) -> None:
    allow(tree, "ts-apis")
    strip_guard(tree, "ts-apis")
    assert check("ts-apis-v0.1.0", tree) == {
        "id": "ts-apis",
        "registry": "npm",
        "dir": "packages/ts/apis",
        "version": "0.1.0",
    }


def test_a_package_without_a_manifest_guard_needs_only_the_allowlist(tree: Path) -> None:
    allow(tree, "elixir")
    assert check("elixir-v0.1.0", tree)["registry"] == "hex"


@pytest.mark.parametrize("tag", ["ts", "ts-v0.1", "v0.1.0", "unknown-v0.1.0", "ts-v0.1.0-"])
def test_a_tag_that_is_not_a_known_release_is_refused(tree: Path, tag: str) -> None:
    allow(tree, "ts", "unknown")
    strip_guard(tree, "ts")
    with pytest.raises(ReleaseError):
        check(tag, tree)


def test_a_prerelease_tag_is_accepted(tree: Path) -> None:
    allow(tree, "elixir")
    assert check("elixir-v0.1.0-rc.1", tree)["version"] == "0.1.0-rc.1"


def test_every_package_name_in_the_allowlist_is_a_known_package() -> None:
    assert all(pkg_id in PACKAGES for pkg_id in json.loads((ROOT / "release/allowed.json").read_text(encoding="utf-8")))
