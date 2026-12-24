"""Tests of install.sh's choice of release.

The pages in testdata/cli-releases are two replies of the GitHub release list, one release per line. Page 1 holds 100
releases and no usable brasili release: its CLI draft and pre-release are newer than the real one. Page 2 holds the
usable release, 1.0.0. A local server serves the list page by page. The test reads the version install.sh tries to
download; the server refuses that download, so nothing is installed.
"""

import os
import re
import subprocess
import threading
import urllib.parse
from collections.abc import Generator
from contextlib import contextmanager
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
INSTALL = ROOT / "release/cli/install.sh"
SAMPLES = ROOT / "scripts/testdata/cli-releases"
PAGE_1 = (SAMPLES / "page1.json").read_bytes()
PAGE_2 = (SAMPLES / "page2.json").read_bytes()
DOWNLOADED = re.compile(r"Downloading \S+/download/rust-cli-v(\S+)/brasili-")


class ReleaseServer(ThreadingHTTPServer):
    """Serves the pages of the release list; each page is one reply."""

    pages: list[bytes]


class ReleaseList(BaseHTTPRequestHandler):
    """Answers /releases with the page asked for, an empty list past the last page, and refuses every other path."""

    def do_GET(self) -> None:
        url = urllib.parse.urlsplit(self.path)
        if url.path != "/releases":
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        server = self.server
        assert isinstance(server, ReleaseServer)
        page = int(urllib.parse.parse_qs(url.query).get("page", ["1"])[0])
        body = server.pages[page - 1] if page <= len(server.pages) else b"[]"
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


@contextmanager
def release_list(tmp_path: Path, pages: list[bytes]) -> Generator[dict[str, str]]:
    """Serve the release list page by page, and yield the environment that points an installer at it."""
    server = ReleaseServer(("127.0.0.1", 0), ReleaseList)
    server.pages = pages
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        base = f"http://127.0.0.1:{server.server_address[1]}"
        yield {
            "PATH": os.environ["PATH"],
            "HOME": str(tmp_path),
            "BRASILI_INSTALL_DIR": str(tmp_path / "bin"),
            "BRASILI_RELEASES_API": f"{base}/releases",
            "BRASILI_DOWNLOAD_URL": base,
        }
    finally:
        server.shutdown()
        server.server_close()


def install(tmp_path: Path, pages: list[bytes], *args: str) -> subprocess.CompletedProcess[str]:
    """Run install.sh against a release list that serves these pages."""
    with release_list(tmp_path, pages) as env:
        return subprocess.run(
            ["sh", str(INSTALL), *args], env=env, capture_output=True, text=True, timeout=60, check=False
        )


def chosen(result: subprocess.CompletedProcess[str]) -> str:
    """Return the version install.sh went to download."""
    match = DOWNLOADED.search(result.stdout)
    assert match is not None, result.stderr
    return match[1]


def test_the_newest_usable_release_is_found_past_the_first_100(tmp_path: Path) -> None:
    assert chosen(install(tmp_path, [PAGE_1, PAGE_2])) == "1.0.0"


def test_a_single_short_page_is_read_and_its_release_found(tmp_path: Path) -> None:
    assert chosen(install(tmp_path, [PAGE_2])) == "1.0.0"


def test_page_one_alone_has_no_usable_release(tmp_path: Path) -> None:
    result = install(tmp_path, [PAGE_1])
    assert result.returncode != 0
    assert "found no brasili release" in result.stderr


def test_the_order_of_a_releases_keys_does_not_matter(tmp_path: Path) -> None:
    # The draft comes first with its keys reordered. Its tag must not be taken for the next release's.
    page = (
        b'[{"draft": true, "prerelease": false, "tag_name": "rust-cli-v2.0.0"},'
        b'{"prerelease": false, "draft": false, "tag_name": "rust-cli-v1.0.0"}]'
    )
    assert chosen(install(tmp_path, [page])) == "1.0.0"


def test_a_list_with_no_brasili_release_is_an_error(tmp_path: Path) -> None:
    result = install(tmp_path, [PAGE_1, b"[]"])
    assert result.returncode != 0
    assert "found no brasili release" in result.stderr


@pytest.mark.parametrize("version", ["1.2.3", "v1.2.3"])
def test_a_pinned_version_skips_the_list(tmp_path: Path, version: str) -> None:
    assert chosen(install(tmp_path, [], version)) == "1.2.3"


@pytest.mark.parametrize("version", ["1.2", "1.2.3-rc.1", "01.2.3", "1.2.3.4", "latest", "vv1.2.3"])
def test_a_pin_that_is_not_x_y_z_is_refused(tmp_path: Path, version: str) -> None:
    result = install(tmp_path, [], version)
    assert result.returncode != 0
    assert "is not X.Y.Z" in result.stderr
