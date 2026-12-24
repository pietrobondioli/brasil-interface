"""Fail when a built package holds a module that only the conformance runner or the tests use.

Usage: pack_check.py ARCHIVE...   or   <listing> | pack_check.py -

Each ARCHIVE is what a registry would receive: an npm .tgz, a wheel or sdist, a .gem, a Hex .tar or a
Composer .tar/.zip. Nested archives (data.tar.gz in a gem, contents.tar.gz in a Hex package) are read too.
With -, standard input is the tree that `dart pub publish --dry-run` prints: only its tree lines count,
each part on its own, and a listing with none fails.
A path is test-only when one of its parts, split on dots and without a leading underscore, is eval,
respond, readers, registry, registry_<area> or <Area>Registry. These are the generated function lists and
the eval programs: the packaging excludes of every package must leave them out.
Java, C#, Go and Rust are checked by their own pack targets, each as its registry receives the package.

A package that holds a table whose licence in spec/data asks for a notice must also hold that table's
notice, <table>.NOTICE.md (DEC-203): cbo.NOTICE.md for the CBO table, banks.NOTICE.md for the bank table.
The licence says which tables these are; ROWS says how to find each one in a package. The archive is read
for one row of the table, its two values in one member. With -, only the paths are known, so the file
name of the generated table is used instead.
"""

import io
import json
import re
import sys
import tarfile
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "spec/data"
TEST_ONLY = re.compile(r"(eval|respond|readers|registry(_\w+)?|\w+registry)", re.IGNORECASE)
NESTED = ("data.tar.gz", "contents.tar.gz")
TREE = re.compile(r"^[│ ]*[├└]── (.+?)(?: \([^)]*\))?$")
# One row of each table with a notice duty: its code and its title, ASCII only, since a package may escape accents.
ROWS = {
    "cbo": ("251205", "Economista"),
    "banks": ("00000208", "BRB - BCO DE BRASILIA S.A."),
}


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


def notice_tables() -> dict[str, tuple[str, str]]:
    """Return the tables whose licence in spec/data asks for a notice, each with its row (DEC-203)."""
    tables: dict[str, tuple[str, str]] = {}
    for path in sorted(DATA.glob("*.json")):
        licence = str(json.loads(path.read_text(encoding="utf-8")).get("licence", ""))
        if "notice" in licence.lower():
            if path.stem not in ROWS:
                sys.exit(f"pack_check: spec/data/{path.name} asks for a notice, and pack_check has no row for it")
            tables[path.stem] = ROWS[path.stem]
    return tables


def table_file(stem: str) -> re.Pattern[str]:
    """Return the name of a table's generated file in a package, such as cbo_data.dart or bank_data.dart."""
    word = stem.removesuffix("s")
    return re.compile(rf"{word}.*data|data.*{word}", re.IGNORECASE)


def has_row(data: bytes, row: tuple[str, str]) -> bool:
    """Whether the bytes hold the row, in UTF-8 or UTF-16 (C# keeps its strings as UTF-16)."""
    return all(v.encode() in data or v.encode("utf-16-le") in data for v in row)


def holds_table(files: list[tuple[str, bytes | None]], row: tuple[str, str], name: re.Pattern[str]) -> bool:
    """Whether a package holds a table: a file has its row, or (listing) is named for it."""
    return any(has_row(data, row) if data is not None else name.search(PurePosixPath(p).name) for p, data in files)


def lacks_notices(files: list[tuple[str, bytes | None]], tables: dict[str, tuple[str, str]]) -> list[str]:
    """Return the tables a package holds without their notice (DEC-203)."""
    names = {PurePosixPath(p).name for p, _ in files}
    return [
        stem
        for stem, row in tables.items()
        if holds_table(files, row, table_file(stem)) and f"{stem}.NOTICE.md" not in names
    ]


def main(argv: list[str]) -> int:
    """Print each test-only path of each archive; exit 1 if there is one, an archive is empty or a notice is missing."""
    if not argv:
        sys.stderr.write(__doc__ or "")
        return 2
    tables = notice_tables()
    failed = False
    for arg in argv:
        files: list[tuple[str, bytes | None]]
        if arg == "-":
            files = [(m[1], None) for line in sys.stdin if (m := TREE.match(line.rstrip()))]
        else:
            files = members(arg, Path(arg).read_bytes())
        bad = [p for p, _ in files if is_test_only(p)]
        for p in bad:
            sys.stderr.write(f"{arg}: test-only module packed: {p}\n")
        if not files:
            sys.stderr.write(f"{arg}: empty archive\n")
        missing = lacks_notices(files, tables)
        for stem in missing:
            sys.stderr.write(f"{arg}: holds the {stem} table and no {stem}.NOTICE.md\n")
        failed = failed or bool(bad) or not files or bool(missing)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
