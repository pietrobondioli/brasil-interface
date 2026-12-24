"""Tests of the release guard.

A release is refused while the id is not allowed, a publish guard is on, a version differs from the tag, or the tag
is not plain X.Y.Z.
"""

import json
import re
import shutil
from pathlib import Path

import pytest
from release_guard import (
    MANIFEST_VERSIONS,
    PACKAGES,
    TAG_ONLY,
    BadTagError,
    GuardOnError,
    NotAllowedError,
    UnknownPackageError,
    VersionError,
    check,
    read_versions,
)

ROOT = Path(__file__).resolve().parent.parent
GUARDED = [pkg_id for pkg_id, pkg in PACKAGES.items() if pkg.guard_file is not None]
SOURCES = [(pkg_id, path, pattern) for pkg_id, sources in MANIFEST_VERSIONS.items() for path, pattern in sources]


def version_of(pkg_id: str) -> str:
    """Return the version the package's own manifests hold. A tag-only package has none, so any version will do."""
    versions = read_versions(pkg_id, ROOT)
    return versions[0][1] if versions else "0.1.0"


@pytest.fixture
def tree(tmp_path: Path) -> Path:
    """Return a copy of the files the guard reads, with nothing allowed yet."""
    paths = [pkg.guard_file for pkg in PACKAGES.values() if pkg.guard_file is not None]
    paths += [path for sources in MANIFEST_VERSIONS.values() for path, _ in sources]
    for path in paths:
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / path, target)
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


def open_release(root: Path, pkg_id: str) -> None:
    """Allow the package and strip its guard, so only the version can refuse it."""
    allow(root, pkg_id)
    if PACKAGES[pkg_id].guard_file is not None:
        strip_guard(root, pkg_id)


def set_version(root: Path, path: str, pattern: str, version: str) -> None:
    """Rewrite the one version a pattern names, the way a release PR edits it."""
    file = root / path
    text = file.read_text(encoding="utf-8")
    new_text = re.sub(pattern, lambda m: m.group(0).replace(m.group(1), version), text, count=1, flags=re.MULTILINE)
    file.write_text(new_text, encoding="utf-8")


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


@pytest.mark.parametrize("pkg_id", MANIFEST_VERSIONS)
def test_the_repo_versions_of_a_package_agree(pkg_id: str) -> None:
    assert len({version for _, version in read_versions(pkg_id, ROOT)}) == 1


@pytest.mark.parametrize("pkg_id", GUARDED)
def test_an_allowed_package_with_its_guard_on_is_refused(tree: Path, pkg_id: str) -> None:
    allow(tree, pkg_id)
    with pytest.raises(GuardOnError):
        check(f"{pkg_id}-v{version_of(pkg_id)}", tree)


@pytest.mark.parametrize("pkg_id", GUARDED)
def test_a_guard_off_but_not_allowed_is_refused(tree: Path, pkg_id: str) -> None:
    strip_guard(tree, pkg_id)
    with pytest.raises(NotAllowedError):
        check(f"{pkg_id}-v{version_of(pkg_id)}", tree)


@pytest.mark.parametrize("pkg_id", PACKAGES)
def test_an_allowed_package_with_its_guard_off_and_matching_versions_is_released(tree: Path, pkg_id: str) -> None:
    open_release(tree, pkg_id)
    pkg = PACKAGES[pkg_id]
    assert check(f"{pkg_id}-v{version_of(pkg_id)}", tree) == {
        "id": pkg_id,
        "registry": pkg.registry,
        "dir": pkg.dir,
        "version": version_of(pkg_id),
    }


def test_allowing_java_does_not_release_java_apis(tree: Path) -> None:
    allow(tree, "java")
    strip_guard(tree, "java")
    with pytest.raises(NotAllowedError):
        check(f"java-apis-v{version_of('java-apis')}", tree)


@pytest.mark.parametrize(
    "tag",
    [
        "ts",
        "ts-v0.1",
        "v0.1.0",
        "ts-v0.1.0-",
        "TS-v0.1.0",
        "ts-v01.0",
        "ts-v0.01.0",
        "ts-v0.1.00",
        "ts-v0.1.0-rc.1",
        "ts-v0.1.0+build",
        "ts-v0.1.0--",
        "ts-v0.1.0.1",
        "java-v0.1.0+1",
    ],
)
def test_a_tag_that_is_not_plain_x_y_z_is_refused(tree: Path, tag: str) -> None:
    open_release(tree, "ts")
    with pytest.raises(BadTagError):
        check(tag, tree)


def test_an_unknown_id_is_refused(tree: Path) -> None:
    allow(tree, "unknown")
    with pytest.raises(UnknownPackageError):
        check("unknown-v1.0.0", tree)


@pytest.mark.parametrize(("pkg_id", "path", "pattern"), SOURCES)
def test_a_manifest_or_pin_with_another_version_is_refused(tree: Path, pkg_id: str, path: str, pattern: str) -> None:
    open_release(tree, pkg_id)
    set_version(tree, path, pattern, "9.9.9")
    with pytest.raises(VersionError):
        check(f"{pkg_id}-v{version_of(pkg_id)}", tree)


def test_a_version_line_that_is_not_found_is_refused(tree: Path) -> None:
    open_release(tree, "ts")
    package_json = tree / "packages/ts/package.json"
    package_json.write_text(package_json.read_text(encoding="utf-8").replace('"version"', '"ver"'), encoding="utf-8")
    with pytest.raises(VersionError):
        check(f"ts-v{version_of('ts')}", tree)


def test_a_tag_only_package_takes_any_version(tree: Path) -> None:
    open_release(tree, "php")
    assert check("php-v9.9.9", tree)["version"] == "9.9.9"


def test_every_package_is_in_exactly_one_version_list() -> None:
    assert set(PACKAGES) == set(MANIFEST_VERSIONS) | set(TAG_ONLY)
    assert not set(MANIFEST_VERSIONS) & set(TAG_ONLY)


@pytest.mark.parametrize("pkg_id", TAG_ONLY)
def test_a_tag_only_package_says_why(pkg_id: str) -> None:
    assert TAG_ONLY[pkg_id].strip()


@pytest.mark.parametrize("pkg_id", PACKAGES)
def test_every_package_dir_exists(pkg_id: str) -> None:
    assert (ROOT / PACKAGES[pkg_id].dir).is_dir()
