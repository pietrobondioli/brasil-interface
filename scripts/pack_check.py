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

Copies and notices (DEC-203). Every archive holds NOTICE, a copy of the root NOTICE, equal to it. Each table in
spec/data has a copyDuty.needs: "notice" (the table's own notice, <table>.NOTICE.md, ships with every package
that holds the table), "credit" (the root NOTICE credits the table), or "none". The root NOTICE must name every
table that is "notice" or "credit". A "notice" table needs a row here (ROWS), so the check finds it in a package.
The archive is read for one row of the table, its two values in one member. With -, only the paths are known,
so the file name of the generated table is used instead.
"""

import io
import json
import re
import sys
import tarfile
import zipfile
from pathlib import Path, PurePosixPath
from typing import cast

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "spec/data"
ROOT_NOTICE = ROOT / "NOTICE"
NEEDS = ("notice", "credit", "none")
TEST_ONLY = re.compile(r"(eval|respond|readers|registry(_\w+)?|\w+registry)", re.IGNORECASE)
NESTED = ("data.tar.gz", "contents.tar.gz")
TREE = re.compile(r"^[│ ]*[├└]── (.+?)(?: \([^)]*\))?$")
# One row of each table that needs its own notice: its code and title, ASCII only (a package may escape accents).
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


def copy_duties() -> dict[str, str]:
    """Return each spec/data table's copyDuty.needs. A table without one, or with another value, stops the check."""
    duties: dict[str, str] = {}
    for path in sorted(DATA.glob("*.json")):
        duty = json.loads(path.read_text(encoding="utf-8")).get("copyDuty")
        if not isinstance(duty, dict):
            sys.exit(f"pack_check: spec/data/{path.name} has no copyDuty.needs (notice, credit or none)")
        needs = cast("dict[str, str]", duty).get("needs", "")
        if needs not in NEEDS:
            sys.exit(f"pack_check: spec/data/{path.name} has no copyDuty.needs (notice, credit or none)")
        duties[path.stem] = needs
    return duties


def notice_tables() -> dict[str, tuple[str, str]]:
    """Return the tables that need their own notice, each with its row, after checking the spec agrees (DEC-203)."""
    names = ROOT_NOTICE.read_text(encoding="utf-8")
    tables: dict[str, tuple[str, str]] = {}
    for stem, needs in copy_duties().items():
        if needs in ("notice", "credit") and f"spec/data/{stem}.json" not in names:
            sys.exit(f"pack_check: the root NOTICE does not name spec/data/{stem}.json, which asks for {needs}")
        if needs != "notice":
            continue
        if stem not in ROWS:
            sys.exit(f"pack_check: spec/data/{stem}.json asks for its notice, and pack_check has no row for it")
        if not (DATA / f"{stem}.NOTICE.md").is_file():
            sys.exit(f"pack_check: spec/data/{stem}.json asks for its notice, and {stem}.NOTICE.md is missing")
        tables[stem] = ROWS[stem]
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
    """Return the tables a package holds without their own notice (DEC-203)."""
    names = {PurePosixPath(p).name for p, _ in files}
    return [
        stem
        for stem, row in tables.items()
        if holds_table(files, row, table_file(stem)) and f"{stem}.NOTICE.md" not in names
    ]


def root_notice_problem(files: list[tuple[str, bytes | None]]) -> str | None:
    """Return why the package's NOTICE is wrong: missing, or not equal to the root NOTICE (DEC-203)."""
    copies = [data for p, data in files if PurePosixPath(p).name == ROOT_NOTICE.name]
    if not copies:
        return "holds no NOTICE"
    if any(data is not None and data != ROOT_NOTICE.read_bytes() for data in copies):
        return "its NOTICE is not equal to the root NOTICE"
    return None


def main(argv: list[str]) -> int:
    """Print each test-only path of each archive; exit 1 if there is one, an archive is empty or a notice is wrong."""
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
        notice = root_notice_problem(files)
        if notice:
            sys.stderr.write(f"{arg}: {notice}\n")
        failed = failed or bool(bad) or not files or bool(missing) or notice is not None
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
