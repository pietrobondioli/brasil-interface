"""Tests that the release guard refuses every release while a publish guard is on or the id is not allowed."""

import json
import shutil
from pathlib import Path

import pytest
from release_guard import PACKAGES, BadTagError, GuardOnError, NotAllowedError, UnknownPackageError, check

ROOT = Path(__file__).resolve().parent.parent
GUARDED = [pkg_id for pkg_id, pkg in PACKAGES.items() if pkg.guard_file is not None]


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


@pytest.mark.parametrize("pkg_id", PACKAGES)
def test_the_repo_as_it_is_refuses_every_package(pkg_id: str) -> None:
    with pytest.raises(NotAllowedError):
        check(f"{pkg_id}-v1.0.0", ROOT)


@pytest.mark.parametrize("pkg_id", GUARDED)
def test_the_repo_manifests_hold_every_publish_guard(pkg_id: str) -> None:
    pkg = PACKAGES[pkg_id]
    assert pkg.guard_file is not None
    assert pkg.guard_text in (ROOT / pkg.guard_file).read_text(encoding="utf-8")


def test_the_repo_allows_nothing() -> None:
    assert json.loads((ROOT / "release/allowed.json").read_text(encoding="utf-8")) == []


@pytest.mark.parametrize("pkg_id", GUARDED)
def test_an_allowed_package_with_its_guard_on_is_refused(tree: Path, pkg_id: str) -> None:
    allow(tree, pkg_id)
    with pytest.raises(GuardOnError):
        check(f"{pkg_id}-v1.0.0", tree)


@pytest.mark.parametrize("pkg_id", GUARDED)
def test_a_guard_off_but_not_allowed_is_refused(tree: Path, pkg_id: str) -> None:
    strip_guard(tree, pkg_id)
    with pytest.raises(NotAllowedError):
        check(f"{pkg_id}-v1.0.0", tree)


@pytest.mark.parametrize("pkg_id", PACKAGES)
def test_an_allowed_package_with_its_guard_off_is_released(tree: Path, pkg_id: str) -> None:
    allow(tree, pkg_id)
    if PACKAGES[pkg_id].guard_file is not None:
        strip_guard(tree, pkg_id)
    pkg = PACKAGES[pkg_id]
    assert check(f"{pkg_id}-v1.0.0", tree) == {
        "id": pkg_id,
        "registry": pkg.registry,
        "dir": pkg.dir,
        "version": "1.0.0",
    }


def test_allowing_java_does_not_release_java_apis(tree: Path) -> None:
    allow(tree, "java")
    strip_guard(tree, "java")
    with pytest.raises(NotAllowedError):
        check("java-apis-v1.0.0", tree)


@pytest.mark.parametrize("tag", ["ts", "ts-v0.1", "v0.1.0", "ts-v0.1.0-", "TS-v0.1.0", "ts-v01.0"])
def test_a_tag_that_is_not_id_v_version_is_refused(tree: Path, tag: str) -> None:
    allow(tree, "ts")
    strip_guard(tree, "ts")
    with pytest.raises(BadTagError):
        check(tag, tree)


def test_an_unknown_id_is_refused(tree: Path) -> None:
    allow(tree, "unknown")
    with pytest.raises(UnknownPackageError):
        check("unknown-v0.1.0", tree)


def test_a_prerelease_tag_is_accepted(tree: Path) -> None:
    allow(tree, "elixir")
    assert check("elixir-v0.1.0-rc.1", tree)["version"] == "0.1.0-rc.1"


@pytest.mark.parametrize("pkg_id", PACKAGES)
def test_every_package_dir_exists(pkg_id: str) -> None:
    assert (ROOT / PACKAGES[pkg_id].dir).is_dir()
