"""Stop a release unless the package is allowed, its publish guard is gone and its versions match the tag.

Usage: release_guard.py <tag> [--root DIR]

A tag is <id>-v<X.Y.Z>, for example ts-v0.1.0: plain X.Y.Z, no leading zeros, no pre-release and no build part.
When the release may go ahead, the script prints id, registry, dir and version as key=value lines for $GITHUB_OUTPUT.
A release needs three things. The id is listed in release/allowed.json. The manifest guard named in PACKAGES is gone.
Every version that MANIFEST_VERSIONS names for the package is the tag's version: the manifest's own version and the pins
to sibling packages. Elixir and PHP have no manifest guard, so for them the allowlist is the only gate.
"""

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

ALLOWED = "release/allowed.json"
SEMVER = r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)"
TAG = re.compile(rf"(?P<id>[a-z0-9-]+)-v(?P<version>{SEMVER})")


@dataclass(frozen=True)
class Package:
    """Where a package lives, which registry it goes to, and the manifest line that blocks it."""

    registry: str
    dir: str
    guard_file: str | None = None
    guard_text: str = ""


PACKAGES: dict[str, Package] = {
    "ts": Package("npm", "packages/ts", "packages/ts/package.json", '"private": true'),
    "ts-apis": Package("npm", "packages/ts/apis", "packages/ts/apis/package.json", '"private": true'),
    "python": Package("pypi", "packages/python", "packages/python/pyproject.toml", "Private :: Do Not Upload"),
    "python-apis": Package(
        "pypi", "packages/python/apis", "packages/python/apis/pyproject.toml", "Private :: Do Not Upload"
    ),
    "rust-core": Package("crates", "packages/rust/core", "packages/rust/core/Cargo.toml", "publish = false"),
    "rust-apis": Package("crates", "packages/rust/apis", "packages/rust/apis/Cargo.toml", "publish = false"),
    "rust-cli": Package("crates", "packages/rust/cli", "packages/rust/cli/Cargo.toml", "publish = false"),
    "csharp": Package(
        "nuget",
        "packages/csharp/src/BrasilInterface",
        "packages/csharp/src/BrasilInterface/BrasilInterface.csproj",
        "<IsPackable>false</IsPackable>",
    ),
    "csharp-apis": Package(
        "nuget",
        "packages/csharp/apis/src/BrasilInterface.Apis",
        "packages/csharp/apis/src/BrasilInterface.Apis/BrasilInterface.Apis.csproj",
        "<IsPackable>false</IsPackable>",
    ),
    # The release job uploads a bundle and never runs mvn deploy, so the release PR deletes this line.
    "java": Package(
        "maven", "packages/java", "packages/java/parent/pom.xml", "<maven.deploy.skip>true</maven.deploy.skip>"
    ),
    "java-apis": Package(
        "maven", "packages/java/apis", "packages/java/parent/pom.xml", "<maven.deploy.skip>true</maven.deploy.skip>"
    ),
    "ruby": Package(
        "rubygems",
        "packages/ruby",
        "packages/ruby/brasil_interface.gemspec",
        '"allowed_push_host" => "not published"',
    ),
    "ruby-apis": Package(
        "rubygems",
        "packages/ruby/apis",
        "packages/ruby/apis/brasil_interface-apis.gemspec",
        '"allowed_push_host" => "not published"',
    ),
    "dart": Package("pub", "packages/dart", "packages/dart/pubspec.yaml", "publish_to: none"),
    "dart-apis": Package("pub", "packages/dart/apis", "packages/dart/apis/pubspec.yaml", "publish_to: none"),
    "elixir": Package("hex", "packages/elixir"),
    "elixir-apis": Package("hex", "packages/elixir/apis"),
    "php": Package("packagist", "packages/php"),
    "php-apis": Package("packagist", "packages/php/apis"),
}

RUST_WORKSPACE = "packages/rust/Cargo.toml"
JAVA_PARENT = "packages/java/parent/pom.xml"
JAVA_PARENT_PIN = r"<artifactId>parent</artifactId>\s*<version>([^<]+)</version>"

# Each entry is (file, pattern). The pattern has one group, the version, and must match exactly once in its file.
# The rust crates take their version from the workspace; the rust cli also pins core and apis by version.
MANIFEST_VERSIONS: dict[str, tuple[tuple[str, str], ...]] = {
    "ts": (("packages/ts/package.json", r'^  "version": "([^"]+)"'),),
    "ts-apis": (("packages/ts/apis/package.json", r'^  "version": "([^"]+)"'),),
    "python": (("packages/python/pyproject.toml", r'^version = "([^"]+)"'),),
    "python-apis": (("packages/python/apis/pyproject.toml", r'^version = "([^"]+)"'),),
    "rust-core": ((RUST_WORKSPACE, r'^version = "([^"]+)"'),),
    "rust-apis": ((RUST_WORKSPACE, r'^version = "([^"]+)"'),),
    "rust-cli": (
        (RUST_WORKSPACE, r'^version = "([^"]+)"'),
        ("packages/rust/cli/Cargo.toml", r'^brasil_interface = \{ path = "\.\./core", version = "([^"]+)" \}'),
        ("packages/rust/cli/Cargo.toml", r'^brasil_interface_apis = \{ path = "\.\./apis", version = "([^"]+)" \}'),
    ),
    "csharp": (("packages/csharp/src/BrasilInterface/BrasilInterface.csproj", r"<Version>([^<]+)</Version>"),),
    "csharp-apis": (
        ("packages/csharp/apis/src/BrasilInterface.Apis/BrasilInterface.Apis.csproj", r"<Version>([^<]+)</Version>"),
    ),
    "java": ((JAVA_PARENT, r"^  <version>([^<]+)</version>"), ("packages/java/pom.xml", JAVA_PARENT_PIN)),
    "java-apis": ((JAVA_PARENT, r"^  <version>([^<]+)</version>"), ("packages/java/apis/pom.xml", JAVA_PARENT_PIN)),
    "ruby": (("packages/ruby/brasil_interface.gemspec", r'^\s*spec\.version = "([^"]+)"'),),
    "ruby-apis": (("packages/ruby/apis/brasil_interface-apis.gemspec", r'^\s*spec\.version = "([^"]+)"'),),
    "dart": (("packages/dart/pubspec.yaml", r"^version: (\S+)$"),),
    "dart-apis": (("packages/dart/apis/pubspec.yaml", r"^version: (\S+)$"),),
    "elixir": (("packages/elixir/mix.exs", r'^\s*version: "([^"]+)"'),),
    "elixir-apis": (("packages/elixir/apis/mix.exs", r'^\s*version: "([^"]+)"'),),
}

# Packages whose version comes only from the tag, with the reason. Every package in PACKAGES is in exactly one of
# MANIFEST_VERSIONS and TAG_ONLY; a test fails otherwise. Go modules have no release job, so they are not listed here.
TAG_ONLY: dict[str, str] = {
    "php": "composer.json has no version field; Packagist takes the version from the mirror's git tag",
    "php-apis": "composer.json has no version field; Packagist takes the version from the mirror's git tag",
}


class ReleaseError(Exception):
    """The release is refused; the message says why. Each refusal has its own subclass."""


class BadTagError(ReleaseError):
    """The tag is not <id>-v<X.Y.Z>."""


class UnknownPackageError(ReleaseError):
    """The tag names an id that is not in PACKAGES."""


class NotAllowedError(ReleaseError):
    """The id is not listed in release/allowed.json."""


class GuardOnError(ReleaseError):
    """The manifest still holds its publish guard."""


class VersionError(ReleaseError):
    """A manifest or pin names another version than the tag, or does not name exactly one version."""


def read_versions(pkg_id: str, root: Path) -> list[tuple[str, str]]:
    """Return (file, version) for every version that MANIFEST_VERSIONS names for the package."""
    found: list[tuple[str, str]] = []
    for path, pattern in MANIFEST_VERSIONS.get(pkg_id, ()):
        matches = re.findall(pattern, (root / path).read_text(encoding="utf-8"), re.MULTILINE)
        if len(matches) != 1:
            msg = f"{path} must name exactly one version with {pattern!r}, found {len(matches)}"
            raise VersionError(msg)
        found.append((path, str(matches[0])))
    return found


def check(tag: str, root: Path) -> dict[str, str]:
    """Return the release outputs for a tag, or raise ReleaseError when the guards say no."""
    match = TAG.fullmatch(tag)
    if match is None:
        msg = f"tag {tag!r} is not <id>-v<X.Y.Z>"
        raise BadTagError(msg)
    pkg_id = match["id"]
    pkg = PACKAGES.get(pkg_id)
    if pkg is None:
        msg = f"unknown package id {pkg_id!r}"
        raise UnknownPackageError(msg)
    allowed: list[str] = json.loads((root / ALLOWED).read_text(encoding="utf-8"))
    if pkg_id not in allowed:
        msg = f"{pkg_id} is not in {ALLOWED}"
        raise NotAllowedError(msg)
    if pkg.guard_file is not None and pkg.guard_text in (root / pkg.guard_file).read_text(encoding="utf-8"):
        msg = f"{pkg.guard_file} still holds the publish guard {pkg.guard_text!r}"
        raise GuardOnError(msg)
    for path, version in read_versions(pkg_id, root):
        if version != match["version"]:
            msg = f"{path} says {version}, the tag says {match['version']}"
            raise VersionError(msg)
    return {"id": pkg_id, "registry": pkg.registry, "dir": pkg.dir, "version": match["version"]}


def main(argv: list[str]) -> int:
    """Run the guard from the command line and return its exit status."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("tag")
    parser.add_argument("--root", type=Path, default=Path())
    args = parser.parse_args(argv)
    try:
        outputs = check(args.tag, args.root)
    except ReleaseError as error:
        sys.stderr.write(f"release refused: {error}\n")
        return 1
    for key, value in outputs.items():
        sys.stdout.write(f"{key}={value}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
