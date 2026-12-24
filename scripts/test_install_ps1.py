"""Tests of install.ps1's choice of release, run under pwsh.

They use the same saved release list as test_install_sh.py. The tests are skipped when pwsh is not on PATH; the repo
dev shell (.#repo) puts it there.
"""

import shutil
import subprocess
from pathlib import Path

import pytest
from test_install_sh import DOWNLOADED, PAGE_1, PAGE_2, chosen, release_list

ROOT = Path(__file__).resolve().parent.parent
INSTALL = ROOT / "release/cli/install.ps1"

pytestmark = pytest.mark.skipif(shutil.which("pwsh") is None, reason="pwsh is not on PATH")


def install(tmp_path: Path, pages: list[bytes], version: str = "") -> subprocess.CompletedProcess[str]:
    """Run install.ps1 under pwsh against a release list that serves these pages."""
    with release_list(tmp_path, pages) as env:
        if version:
            env["BRASILI_VERSION"] = version
        return subprocess.run(
            ["pwsh", "-NoProfile", "-File", str(INSTALL)],
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )


def test_the_newest_usable_release_is_found_past_the_first_100(tmp_path: Path) -> None:
    assert chosen(install(tmp_path, [PAGE_1, PAGE_2])) == "1.0.0"


def test_a_single_short_page_is_read_and_its_release_found(tmp_path: Path) -> None:
    assert chosen(install(tmp_path, [PAGE_2])) == "1.0.0"


def test_page_one_alone_has_no_usable_release(tmp_path: Path) -> None:
    result = install(tmp_path, [PAGE_1])
    assert result.returncode != 0
    assert "found no brasili release" in result.stderr


@pytest.mark.parametrize("version", ["1.2.3", "v1.2.3"])
def test_a_pinned_version_skips_the_list(tmp_path: Path, version: str) -> None:
    assert chosen(install(tmp_path, [], version)) == "1.2.3"


@pytest.mark.parametrize("version", ["1.2", "1.2.3-rc.1", "01.2.3", "1.2.3.4", "latest", "vv1.2.3", "V1.2.3"])
def test_a_pin_that_is_not_x_y_z_is_refused(tmp_path: Path, version: str) -> None:
    result = install(tmp_path, [], version)
    assert result.returncode != 0
    assert "is not X.Y.Z" in result.stderr
    assert DOWNLOADED.search(result.stdout) is None
