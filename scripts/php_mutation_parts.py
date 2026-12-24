"""Print the PHP source files of one part of a mutation run, for `make mutation SHARD=k/n` in packages/php.

Infection has no parts of its own, so the mutation workflow passes each part's files to Infection as paths. The files
are the ones Infection mutates: every *.php under source.directories of packages/php/infection.json5. Each is in exactly
one part. A file's work is its statements: the lines that are not blank or a comment and end with ';'. Lines of code
would not do: the generated data files are class constants with no statement, so Infection never mutates them, and
counting lines put two of them alone in parts, with no mutant. Files go largest first into the part with the least work
so far (ties: the lowest part, then the path), so the split is a pure function of the files and every job computes the
same one. A part with no file is an error, not an empty list: Infection would mutate everything.

The paths are absolute and real. Infection matches a positional path as an unanchored regex on each file's real path, so
a relative "src/Date.php" also matches "apis/src/Date.php", and the file would run in two parts. An absolute path holds
the whole directory, so it matches its own file only.

Usage: python3 -I scripts/php_mutation_parts.py K/N [PHP_DIR]   (K counts from 0; PHP_DIR defaults to packages/php)
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHP = ROOT / "packages" / "php"
COMMENT_PREFIXES = ("//", "#", "*", "/*")


def sources(php: Path) -> list[str]:
    """Return the PHP files Infection mutates, relative to php, sorted."""
    config = json.loads((php / "infection.json5").read_text(encoding="utf-8"))
    return sorted(
        path.relative_to(php).as_posix()
        for directory in config["source"]["directories"]
        for path in (php / directory).rglob("*.php")
    )


def statements(path: Path) -> int:
    """Return the lines that are not blank or a comment and end with ';'."""
    lines = path.read_text(encoding="utf-8").splitlines()
    return sum(
        1
        for line in lines
        if line.strip() and not line.lstrip().startswith(COMMENT_PREFIXES) and line.rstrip().endswith(";")
    )


def parts(php: Path, count: int) -> list[list[str]]:
    """Split the sources into count parts of about the same statements."""
    work = {name: statements(php / name) for name in sources(php)}
    groups: list[list[str]] = [[] for _ in range(count)]
    load = [0] * count
    for name in sorted(work, key=lambda name: (-work[name], name)):
        least = min(range(count), key=lambda part: (load[part], part))
        groups[least].append(name)
        load[least] += work[name]
    return [sorted(group) for group in groups]


def part_paths(php: Path, part: int, count: int) -> list[str]:
    """Return the absolute real paths of part K of N, the positional paths Infection gets."""
    php = php.resolve()
    return [str(php / name) for name in parts(php, count)[part]]


def main(argv: list[str]) -> int:
    """Print the paths of part K/N; return 1, and print nothing, when that part has no file."""
    part, count = (int(number) for number in argv[1].split("/", 1))
    php = Path(argv[2]) if argv[2:] else PHP
    paths = part_paths(php, part, count)
    if not paths:
        sys.stderr.write(f"php_mutation_parts: part {part} of {count} has no file\n")
        return 1
    sys.stdout.write("\n".join(paths) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
