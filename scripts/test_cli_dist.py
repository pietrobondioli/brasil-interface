"""Tests that the package manager files point at the right archives with the checksums from SHA256SUMS."""

import io
import json
import tarfile
import zipfile
from pathlib import Path

import pytest
from cli_dist import NOTICES, TARGETS, MissingChecksumError, formula, main, read_sums, winget

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://example.test/rust-cli-v1.2.3"


def fake_sums() -> dict[str, str]:
    return {t.archive: f"{i:064x}" for i, t in enumerate(TARGETS, start=1)}


@pytest.fixture
def dist(tmp_path: Path) -> Path:
    """Return a release folder with one archive per target, each holding a tiny binary, and SHA256SUMS."""
    folder = tmp_path / "release"
    folder.mkdir()
    for target in TARGETS:
        data = f"binary for {target.triple}".encode()
        path = folder / target.archive
        if path.suffix == ".zip":
            with zipfile.ZipFile(path, "w") as z:
                z.writestr(target.exe, data)
        else:
            with tarfile.open(path, "w:gz") as t:
                info = tarfile.TarInfo(target.exe)
                info.size = len(data)
                t.addfile(info, io.BytesIO(data))
    lines = [f"{digest}  {name}" for name, digest in fake_sums().items()]
    (folder / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return folder


def test_read_sums_parses_sha256sum_output() -> None:
    assert read_sums("ab  one.tar.gz\ncd  two.zip\n\n") == {"one.tar.gz": "ab", "two.zip": "cd"}


def test_formula_has_every_unix_archive_with_its_checksum() -> None:
    sums = fake_sums()
    text = formula("1.2.3", BASE, sums)
    for target in TARGETS:
        if target.os == "win32":
            assert target.archive not in text
        else:
            assert f'url "{BASE}/{target.archive}"\n      sha256 "{sums[target.archive]}"' in text
    assert 'version "1.2.3"' in text
    assert "doc.install " + ", ".join(f'"{notice}"' for notice in NOTICES) in text


def test_winget_points_at_the_windows_zip_with_an_uppercase_checksum() -> None:
    sums = fake_sums()
    windows = next(t for t in TARGETS if t.os == "win32")
    manifests = winget("1.2.3", BASE, sums)
    installer = manifests["winget/manifests/b/BrasilInterface/Brasili/1.2.3/BrasilInterface.Brasili.installer.yaml"]
    assert f"InstallerUrl: {BASE}/{windows.archive}" in installer
    assert f"InstallerSha256: {sums[windows.archive].upper()}" in installer
    assert len(manifests) == 3
    assert all("PackageVersion: 1.2.3" in text for text in manifests.values())


def test_a_missing_checksum_is_refused() -> None:
    sums = fake_sums()
    del sums[TARGETS[0].archive]
    with pytest.raises(MissingChecksumError):
        formula("1.2.3", BASE, sums)


def test_main_writes_npm_packages_with_executable_binaries(dist: Path, tmp_path: Path) -> None:
    out = tmp_path / "out"
    assert main(["--version", "1.2.3", "--dist", str(dist), "--out", str(out), "--root", str(ROOT)]) == 0
    wrapper = json.loads((out / "npm/brasili/package.json").read_text(encoding="utf-8"))
    assert wrapper["optionalDependencies"] == {t.npm: "1.2.3" for t in TARGETS}
    assert (out / "npm/brasili/bin/brasili.js").is_file()
    for target in TARGETS:
        folder = out / "npm" / target.npm.split("/")[1]
        manifest = json.loads((folder / "package.json").read_text(encoding="utf-8"))
        assert (manifest["name"], manifest["os"], manifest["cpu"]) == (target.npm, [target.os], [target.cpu])
        binary = folder / "bin" / target.exe
        assert binary.read_bytes() == f"binary for {target.triple}".encode()
        assert binary.stat().st_mode & 0o111
        assert manifest["files"] == ["bin", *NOTICES]
        for notice in NOTICES:
            assert (folder / notice).read_bytes() == (ROOT / "packages/rust/core" / notice).read_bytes()
        assert (folder / "NOTICE").read_bytes() == (ROOT / "NOTICE").read_bytes()
    assert (out / "brew/brasili.rb").is_file()


def test_main_fails_when_sha256sums_lacks_an_archive(dist: Path, tmp_path: Path) -> None:
    sums = dist / "SHA256SUMS"
    sums.write_text("".join(sums.read_text(encoding="utf-8").splitlines(keepends=True)[1:]), encoding="utf-8")
    assert main(["--version", "1.2.3", "--dist", str(dist), "--out", str(tmp_path / "out")]) == 1
