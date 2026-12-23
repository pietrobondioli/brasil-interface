"""Fail when a built package holds a module that only the conformance runner or the tests use.

Usage: pack_check.py ARCHIVE...   or   <listing> | pack_check.py -

Each ARCHIVE is what a registry would receive: an npm .tgz, a wheel or sdist, a .gem, a Hex .tar or a
Composer .tar/.zip. Nested archives (data.tar.gz in a gem, contents.tar.gz in a Hex package) are read too.
With -, standard input is the tree that `dart pub publish --dry-run` prints: only its tree lines count,
each part on its own, and a listing with none fails.
A path is test-only when one of its parts, split on dots and without a leading underscore, is eval,
respond, readers, registry, registry_<area> or <Area>Registry. These are the generated function lists and
the eval programs: the packaging excludes of every package must leave them out.
Java, C#, Go and Rust need no check: their runner code sits in a test source set, a project that is not
packed, an internal package with no public surface, or a crate with publish = false.
"""

import io
import re
import sys
import tarfile
import zipfile
from pathlib import Path

TEST_ONLY = re.compile(r"(eval|respond|readers|registry(_\w+)?|\w+registry)", re.IGNORECASE)
NESTED = ("data.tar.gz", "contents.tar.gz")
TREE = re.compile(r"^[│ ]*[├└]── (.+?)(?: \([^)]*\))?$")


def is_test_only(path: str) -> bool:
    """Whether a packed path is a runner or test module."""
    return any(TEST_ONLY.fullmatch(token.lstrip("_")) for part in path.split("/") for token in part.split("."))


def members(name: str, data: bytes) -> list[str]:
    """Every file path in an archive, nested archives included."""
    if zipfile.is_zipfile(io.BytesIO(data)):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            return [n for n in z.namelist() if not n.endswith("/")]
    paths: list[str] = []
    with tarfile.open(fileobj=io.BytesIO(data)) as t:
        for m in t.getmembers():
            if not m.isfile():
                continue
            if m.name in NESTED:
                f = t.extractfile(m)
                if f is not None:
                    paths += members(f"{name}/{m.name}", f.read())
            else:
                paths.append(m.name)
    return paths


def main(argv: list[str]) -> int:
    """Print each test-only path of each archive; exit 1 if there is one or an archive is empty."""
    if not argv:
        sys.stderr.write(__doc__ or "")
        return 2
    failed = False
    for arg in argv:
        if arg == "-":
            found = [m[1] for line in sys.stdin if (m := TREE.match(line.rstrip()))]
        else:
            found = members(arg, Path(arg).read_bytes())
        bad = [p for p in found if is_test_only(p)]
        for p in bad:
            sys.stderr.write(f"{arg}: test-only module packed: {p}\n")
        if not found:
            sys.stderr.write(f"{arg}: empty archive\n")
        failed = failed or bool(bad) or not found
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
