"""Check that every commit on a branch follows Conventional Commits.

Subject: `type(scope)!: text`, at most 100 characters, no trailing period.
Types: the Conventional Commits set plus `spec` (spec changes) and `spec-draft` (only in old history).
Merge commits (`Merge ...`) pass: stacked branches take their parent by merge.

Usage: python3 -I scripts/commit_lint.py BASE   (checks BASE..HEAD)
"""

import re
import subprocess
import sys

TYPES = (
    "feat",
    "fix",
    "refactor",
    "perf",
    "test",
    "docs",
    "build",
    "ci",
    "chore",
    "style",
    "revert",
    "spec",
    "spec-draft",
)
SUBJECT = re.compile(rf"^({'|'.join(TYPES)})(\([a-z0-9][a-z0-9-]*\))?!?: \S.*$")
MAX_LENGTH = 100


def problem(subject: str) -> str | None:
    """Return why a subject is rejected, or None when it passes."""
    if subject.startswith("Merge "):
        return None
    if not SUBJECT.match(subject):
        return f"not 'type(scope): text' with type in {', '.join(TYPES)}"
    if len(subject) > MAX_LENGTH:
        return f"longer than {MAX_LENGTH} characters"
    if subject.endswith("."):
        return "ends with a period"
    return None


def subjects(base: str) -> list[tuple[str, str]]:
    """Return (sha, subject) for each commit in BASE..HEAD."""
    out = subprocess.run(
        ["git", "log", "--format=%h%x00%s", f"{base}..HEAD"],
        capture_output=True,
        text=True,
        check=True,
    )
    pairs: list[tuple[str, str]] = []
    for line in out.stdout.splitlines():
        sha, _, subject = line.partition("\0")
        pairs.append((sha, subject))
    return pairs


def main(argv: list[str]) -> int:
    """Print every bad subject; exit 1 if there is one."""
    bad = [(sha, s, why) for sha, s in subjects(argv[0]) if (why := problem(s))]
    for sha, s, why in bad:
        sys.stdout.write(f"{sha} {s!r}: {why}\n")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
