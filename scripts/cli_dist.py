"""Write the Homebrew formula, the WinGet manifests and the npm packages for one brasili release.

Usage: cli_dist.py --version V --dist DIR --out DIR [--base-url URL] [--root DIR]

DIR holds the release files and their SHA256SUMS, as cli-build.yml makes them. The formula and the manifests
point at the archives of the GitHub release rust-cli-v<V> (or --base-url) with the checksums from SHA256SUMS.
The npm folders are ready for `npm pack`: one package per platform holding its binary, and the wrapper
@brasil-interface/brasili, whose optionalDependencies pick the right one. No install script downloads anything.
"""

import argparse
import json
import shutil
import sys
import tarfile
import zipfile
from dataclasses import dataclass
from pathlib import Path

RELEASES = "https://github.com/brasil-interface/brasil-interface/releases/download"
REPOSITORY = {
    "type": "git",
    "url": "git+https://github.com/brasil-interface/brasil-interface.git",
    "directory": "packages/rust/cli",
}
DESCRIPTION = "Command line and MCP server for Brazilian documents, municipalities, holidays, Pix codes and boletos"
WINGET_ID = "BrasilInterface.Brasili"
WINGET_SCHEMA = "1.10.0"
# The notices the packages carry: the root NOTICE, and one for each bundled table with a notice duty (DEC-203).
NOTICES = ("NOTICE", "cbo.NOTICE.md", "banks.NOTICE.md")


@dataclass(frozen=True)
class Target:
    """One prebuilt brasili: its Rust target triple and Node's names for its OS and CPU."""

    triple: str
    os: str
    cpu: str

    @property
    def archive(self) -> str:
        """The release archive's file name."""
        return f"brasili-{self.triple}.{'zip' if self.os == 'win32' else 'tar.gz'}"

    @property
    def exe(self) -> str:
        """The binary's file name inside the archive."""
        return "brasili.exe" if self.os == "win32" else "brasili"

    @property
    def npm(self) -> str:
        """The npm package that carries this binary."""
        return f"@brasil-interface/brasili-{self.os}-{self.cpu}"


TARGETS = (
    Target("x86_64-unknown-linux-musl", "linux", "x64"),
    Target("aarch64-unknown-linux-musl", "linux", "arm64"),
    Target("aarch64-apple-darwin", "darwin", "arm64"),
    Target("x86_64-apple-darwin", "darwin", "x64"),
    Target("x86_64-pc-windows-msvc", "win32", "x64"),
)


class MissingChecksumError(Exception):
    """SHA256SUMS has no line for a file the release needs."""


def read_sums(text: str) -> dict[str, str]:
    """Map file name to SHA-256 from a `sha256sum` listing."""
    sums: dict[str, str] = {}
    for line in text.splitlines():
        digest, _, name = line.partition("  ")
        if name:
            sums[name] = digest
    return sums


def checksum(sums: dict[str, str], name: str) -> str:
    """Return the SHA-256 of one file, or raise MissingChecksumError."""
    if name not in sums:
        msg = f"SHA256SUMS has no line for {name}"
        raise MissingChecksumError(msg)
    return sums[name]


def formula(version: str, base: str, sums: dict[str, str]) -> str:
    """Return the Homebrew formula, for Formula/brasili.rb in brasil-interface/homebrew-tap."""
    blocks: list[str] = []
    for os, brew_os in (("darwin", "on_macos"), ("linux", "on_linux")):
        blocks.append(f"  {brew_os} do")
        for target in (t for t in TARGETS if t.os == os):
            cpu = "on_arm" if target.cpu == "arm64" else "on_intel"
            blocks += [
                f"    {cpu} do",
                f'      url "{base}/{target.archive}"',
                f'      sha256 "{checksum(sums, target.archive)}"',
                "    end",
            ]
        blocks.append("  end")
    return "\n".join(
        [
            "class Brasili < Formula",
            '  desc "CLI and MCP server for Brazilian documents, Pix codes and boletos"',
            '  homepage "https://brasil-interface.com.br/en/cli/"',
            f'  version "{version}"',
            '  license "MIT"',
            "",
            *blocks,
            "",
            "  def install",
            '    bin.install "brasili"',
            "    doc.install " + ", ".join(f'"{notice}"' for notice in NOTICES),
            "  end",
            "",
            "  test do",
            '    assert_equal "true", shell_output("#{bin}/brasili cpf is-valid 172.868.097-25").strip',
            "  end",
            "end",
            "",
        ]
    )


def winget(version: str, base: str, sums: dict[str, str]) -> dict[str, str]:
    """Return the three WinGet manifests, keyed by winget/ plus their path in microsoft/winget-pkgs."""
    windows = next(t for t in TARGETS if t.os == "win32")
    folder = f"winget/manifests/b/{WINGET_ID.replace('.', '/')}/{version}/{WINGET_ID}"

    def manifest(kind: str, schema: str, body: list[str]) -> str:
        head = [
            f"# yaml-language-server: $schema=https://aka.ms/winget-manifest.{schema}.{WINGET_SCHEMA}.schema.json",
            f"PackageIdentifier: {WINGET_ID}",
            f"PackageVersion: {version}",
        ]
        return "\n".join([*head, *body, f"ManifestType: {kind}", f"ManifestVersion: {WINGET_SCHEMA}", ""])

    return {
        f"{folder}.yaml": manifest("version", "version", ["DefaultLocale: en-US"]),
        f"{folder}.installer.yaml": manifest(
            "installer",
            "installer",
            [
                "InstallerType: zip",
                "NestedInstallerType: portable",
                "NestedInstallerFiles:",
                f"  - RelativeFilePath: {windows.exe}",
                "    PortableCommandAlias: brasili",
                "Installers:",
                "  - Architecture: x64",
                f"    InstallerUrl: {base}/{windows.archive}",
                f"    InstallerSha256: {checksum(sums, windows.archive).upper()}",
            ],
        ),
        f"{folder}.locale.en-US.yaml": manifest(
            "defaultLocale",
            "defaultLocale",
            [
                "PackageLocale: en-US",
                "Publisher: brasil-interface",
                "PublisherUrl: https://github.com/brasil-interface",
                "PackageName: brasili",
                "PackageUrl: https://brasil-interface.com.br/en/cli/",
                "License: MIT",
                "LicenseUrl: https://github.com/brasil-interface/brasil-interface/blob/main/packages/rust/cli/LICENSE",
                f"ShortDescription: {DESCRIPTION}.",
                "Moniker: brasili",
                "Tags: [brazil, cpf, cnpj, boleto, pix, mcp, cli]",
            ],
        ),
    }


def extract(archive: Path, member: str, dest: Path) -> None:
    """Copy one file out of a .tar.gz or .zip, executable."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if archive.suffix == ".zip":
        with zipfile.ZipFile(archive) as z, z.open(member) as src, dest.open("wb") as out:
            shutil.copyfileobj(src, out)
    else:
        with tarfile.open(archive) as t:
            src = t.extractfile(member)
            if src is None:
                msg = f"{member} in {archive} is not a file"
                raise FileNotFoundError(msg)
            with src, dest.open("wb") as out:
                shutil.copyfileobj(src, out)
    dest.chmod(0o755)


def write_package(folder: Path, manifest: dict[str, object], root: Path) -> None:
    """Write package.json and the license into one npm package folder."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "package.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    shutil.copy(root / "packages/rust/cli/LICENSE", folder / "LICENSE")


def npm_packages(version: str, dist: Path, out: Path, root: Path) -> None:
    """Write one npm package folder per platform and the wrapper, under out/."""
    common: dict[str, object] = {"version": version, "license": "MIT", "repository": REPOSITORY}
    for target in TARGETS:
        folder = out / target.npm.split("/")[1]
        extract(dist / target.archive, target.exe, folder / "bin" / target.exe)
        for notice in NOTICES:
            shutil.copy(root / "packages/rust/core" / notice, folder / notice)
        manifest = {
            "name": target.npm,
            "description": f"The brasili binary for {target.os}-{target.cpu}. Install @brasil-interface/brasili.",
            **common,
            "os": [target.os],
            "cpu": [target.cpu],
            "files": ["bin", *NOTICES],
        }
        write_package(folder, manifest, root)
    wrapper = out / "brasili"
    (wrapper / "bin").mkdir(parents=True, exist_ok=True)
    shutil.copy(root / "release/cli/npm/brasili.js", wrapper / "bin/brasili.js")
    shutil.copy(root / "release/cli/npm/README.md", wrapper / "README.md")
    manifest = {
        "name": "@brasil-interface/brasili",
        "description": DESCRIPTION,
        **common,
        "homepage": "https://brasil-interface.com.br/en/cli/",
        "bin": {"brasili": "bin/brasili.js"},
        "files": ["bin"],
        "engines": {"node": ">=18"},
        "optionalDependencies": {t.npm: version for t in TARGETS},
    }
    write_package(wrapper, manifest, root)


def main(argv: list[str]) -> int:
    """Write everything for one release and return the exit status."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--version", required=True)
    parser.add_argument("--dist", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--base-url", help="where the archives are; default: the GitHub release of the version")
    parser.add_argument("--root", type=Path, default=Path())
    args = parser.parse_args(argv)
    version: str = args.version
    base: str = args.base_url or f"{RELEASES}/rust-cli-v{version}"
    try:
        sums = read_sums((args.dist / "SHA256SUMS").read_text(encoding="utf-8"))
        files = {"brew/brasili.rb": formula(version, base, sums), **winget(version, base, sums)}
    except MissingChecksumError as error:
        sys.stderr.write(f"cli_dist: {error}\n")
        return 1
    for rel, text in files.items():
        path = args.out / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    npm_packages(version, args.dist, args.out / "npm", args.root)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
