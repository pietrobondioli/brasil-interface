"""Print the PHP source files of one part of a mutation run, for `make mutation SHARD=k/n` in packages/php.

Infection has no parts of its own, so the mutation workflow passes each part's files to --filter. Every *.php under
src and apis/src is in exactly one part. A file's work is its lines of code (not blank, not a comment line). Files go
largest first into the part with the least work so far (ties: the lowest part, then the path), so the split is a pure
function of the files and every job computes the same one.

Usage: python3 -I scripts/php_mutation_parts.py K/N [PHP_DIR]   (K counts from 0; PHP_DIR defaults to packages/php)
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHP = ROOT / "packages" / "php"
SOURCES = ("src", "apis/src")
COMMENT_PREFIXES = ("//", "#", "*", "/*")


def sources(php: Path) -> list[str]:
    """Return the PHP files Infection mutates (infection.json5 source.directories), relative to php, sorted."""
    return sorted(
        path.relative_to(php).as_posix() for directory in SOURCES for path in (php / directory).rglob("*.php")
    )


def lines_of_code(path: Path) -> int:
    """Return the lines that are neither blank nor a comment line."""
    lines = path.read_text(encoding="utf-8").splitlines()
    return sum(1 for line in lines if line.strip() and not line.lstrip().startswith(COMMENT_PREFIXES))


def parts(php: Path, count: int) -> list[list[str]]:
    """Split the sources into count parts of about the same lines of code."""
    work = {name: lines_of_code(php / name) for name in sources(php)}
    groups: list[list[str]] = [[] for _ in range(count)]
    load = [0] * count
    for name in sorted(work, key=lambda name: (-work[name], name)):
        least = min(range(count), key=lambda part: (load[part], part))
        groups[least].append(name)
        load[least] += work[name]
    return [sorted(group) for group in groups]


def main(argv: list[str]) -> int:
    """Print the files of part K/N, then return the exit status."""
    part, count = (int(number) for number in argv[1].split("/", 1))
    php = Path(argv[2]) if argv[2:] else PHP
    sys.stdout.write("\n".join(parts(php, count)[part]) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
