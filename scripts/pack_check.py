"""Fail when a built package holds a module that only the conformance runner or the tests use.

Usage: pack_check.py ARCHIVE...   or   <listing> | pack_check.py -

Each ARCHIVE is what a registry would receive: an npm .tgz, a wheel or sdist, a .gem, a Hex .tar or a
Composer .tar/.zip. Nested archives (data.tar.gz in a gem, contents.tar.gz in a Hex package) are read too.
With -, the paths come from standard input, one per line; the tree that `dart pub publish --dry-run`
prints also works, as each part is checked on its own.
A path is test-only when one of its parts, split on dots and without a leading underscore, is eval,
respond, readers, registry, registry_<area> or <Area>Registry. These are the generated function lists and
the eval programs: the packaging excludes of every package must leave them out.
Java, C#, Go and Rust are checked by their own pack targets, each as its registry receives the package.

A package that holds the CBO table (spec/data/cbo.json, DEC-121) must also hold cbo.NOTICE.md (DEC-203). The
archive is read for two values of one table row; with -, only the paths are known, so the file name of the
generated table is used instead.
"""

import io
import re
import sys
import tarfile
import zipfile
from pathlib import Path, PurePosixPath

TEST_ONLY = re.compile(r"(eval|respond|readers|registry(_\w+)?|\w+registry)", re.IGNORECASE)
NESTED = ("data.tar.gz", "contents.tar.gz")
TREE = re.compile(r"^[\s│├└─]*|\s*\([^)]*\)\s*$")
# One row of spec/data/cbo.json: its code and its title.
CBO_ROW = ("251205", "Economista")
CBO_TABLE_NAME = re.compile(r"cbo.*data|data.*cbo", re.IGNORECASE)
NOTICE = "cbo.NOTICE.md"


def is_test_only(path: str) -> bool:
    """Whether a packed path is a runner or test module."""
    return any(TEST_ONLY.fullmatch(token.lstrip("_")) for part in path.split("/") for token in part.split("."))


def members(name: str, data: bytes) -> list[tuple[str, bytes | None]]:
    """Every file of an archive as (path, contents), nested archives included. With -, contents are None."""
    if zipfile.is_zipfile(io.BytesIO(data)):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            return [(n, z.read(n)) for n in z.namelist() if not n.endswith("/")]
    files: list[tuple[str, bytes | None]] = []
    with tarfile.open(fileobj=io.BytesIO(data)) as t:
        for m in t.getmembers():
            if not m.isfile():
                continue
            f = t.extractfile(m)
            if f is None:
                continue
            if m.name in NESTED:
                files += members(f"{name}/{m.name}", f.read())
            else:
                files.append((m.name, f.read()))
    return files


def has_row(data: bytes) -> bool:
    """Whether the bytes hold one row of the table, in UTF-8 or UTF-16 (C# keeps its strings as UTF-16)."""
    return all(v.encode() in data or v.encode("utf-16-le") in data for v in CBO_ROW)


def holds_cbo_table(files: list[tuple[str, bytes | None]]) -> bool:
    """Whether a package holds the CBO table: a file has its row's code and title, or (listing) is named for it."""
    return any(
        has_row(data) if data is not None else CBO_TABLE_NAME.search(PurePosixPath(p).name) for p, data in files
    )


def lacks_notice(files: list[tuple[str, bytes | None]]) -> bool:
    """Whether a package holds the CBO table without cbo.NOTICE.md (DEC-203)."""
    return holds_cbo_table(files) and not any(PurePosixPath(p).name == NOTICE for p, _ in files)


def main(argv: list[str]) -> int:
    """Print each test-only path of each archive; exit 1 if there is one or an archive is empty."""
    if not argv:
        sys.stderr.write(__doc__ or "")
        return 2
    failed = False
    for arg in argv:
        if arg == "-":
            files: list[tuple[str, bytes | None]] = [
                (p, None) for line in sys.stdin if (p := TREE.sub("", line.rstrip()))
            ]
        else:
            files = members(arg, Path(arg).read_bytes())
        bad = [p for p, _ in files if is_test_only(p)]
        for p in bad:
            sys.stderr.write(f"{arg}: test-only module packed: {p}\n")
        if not files:
            sys.stderr.write(f"{arg}: empty archive\n")
        notice = lacks_notice(files)
        if notice:
            sys.stderr.write(f"{arg}: holds the CBO table and no {NOTICE}\n")
        failed = failed or bool(bad) or not files or notice
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
