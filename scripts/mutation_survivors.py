"""List the mutants that survived in the changed files, for the job summary of a mutation run on a branch.

Each tool leaves its own report in the unit's directory, or in its apis/ (Go: brasilinterface-apis/) module:
Stryker (ts, csharp), PIT (java), gremlins (go), cargo-mutants (rust), Infection (php, build/infection.json) and
mutmut (python). A survivor is a mutant no test killed, covered or not.

Usage: python3 -I scripts/mutation_survivors.py UNIT_DIR [CHANGED_FILE ...]
CHANGED_FILE paths are from the repo root (git diff --name-only). Prints a Markdown list.
"""

import json
import re
import sys
from collections.abc import Iterator
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# A survivor: its file from the repo root, its line (None when the tool gives none) and what was mutated.
Survivor = tuple[str, int | None, str]
PIT_MUTATION = re.compile(r"<mutation [^>]*status='(SURVIVED|NO_COVERAGE)'.*?</mutation>", re.DOTALL)
MUTMUT_SURVIVED = {0, 5, 33}  # mutmut 3 exit codes: the tests passed on the mutant (0), or no test ran it


def from_root(path: str, base: Path, root: Path) -> str:
    """Return a report's file path from the repo root; a relative path is from the module the tool ran in."""
    full = Path(path) if Path(path).is_absolute() else root / base / path
    return full.resolve().relative_to(root.resolve()).as_posix()


def stryker(report: Path, base: Path, root: Path) -> Iterator[Survivor]:
    """Survivors in a Stryker report (mutation-testing-report-schema)."""
    for name, data in json.loads(report.read_text(encoding="utf-8"))["files"].items():
        for m in data["mutants"]:
            if m["status"] in ("Survived", "NoCoverage"):
                what = f"{m['mutatorName']}: {m.get('replacement', '')}".rstrip(": ")
                yield from_root(name, base, root), m["location"]["start"]["line"], what


def pit(report: Path, base: Path, _root: Path) -> Iterator[Survivor]:
    """Survivors in PIT's mutations.xml."""
    for m in PIT_MUTATION.finditer(report.read_text(encoding="utf-8")):

        def tag(name: str, text: str = m.group(0)) -> str:
            found = re.search(rf"<{name}>(.*?)</{name}>", text)
            return found.group(1) if found else ""

        package = tag("mutatedClass").rpartition(".")[0].replace(".", "/")
        path = (base / "src/main/java" / package / tag("sourceFile")).as_posix()
        yield path, int(tag("lineNumber")), tag("description")


def gremlins(report: Path, base: Path, root: Path) -> Iterator[Survivor]:
    """Survivors in a gremlins JSON report."""
    for f in json.loads(report.read_text(encoding="utf-8"))["files"]:
        for m in f["mutations"]:
            if m["status"] in ("LIVED", "NOT COVERED", "ERRORED"):
                what = m["type"] if m["status"] != "ERRORED" else f"{m['type']} (errored: not killed)"
                yield from_root(f["file_name"], base, root), m["line"], what


def cargo_mutants(report: Path, base: Path, root: Path) -> Iterator[Survivor]:
    """Survivors (missed mutants) in a cargo-mutants outcomes.json."""
    for o in json.loads(report.read_text(encoding="utf-8"))["outcomes"]:
        mutant = o["scenario"].get("Mutant") if isinstance(o["scenario"], dict) else None
        if mutant and o["summary"] == "MissedMutant":
            yield from_root(mutant["file"], base, root), mutant["span"]["start"]["line"], mutant["name"]


def infection(report: Path, base: Path, root: Path) -> Iterator[Survivor]:
    """Survivors (escaped and not covered) in an Infection JSON log."""
    log = json.loads(report.read_text(encoding="utf-8"))
    for m in [r["mutator"] for r in log["escaped"] + log["uncovered"]]:
        yield from_root(m["originalFilePath"], base, root), m["originalStartLine"], m["mutatorName"]


def mutmut(meta: Path, base: Path, root: Path) -> Iterator[Survivor]:
    """Survivors in one mutmut 3 meta file (mutants/<source>.meta)."""
    source = meta.relative_to(root / base / "mutants").with_suffix("")
    for key, code in json.loads(meta.read_text(encoding="utf-8"))["exit_code_by_key"].items():
        if code in MUTMUT_SURVIVED:
            yield (base / source).as_posix(), None, key.rpartition(".")[2]


READERS = [
    ("reports/**/mutation.json", stryker),
    ("reports/**/mutation-report.json", stryker),
    ("target/pit-reports/mutations.xml", pit),
    ("coverage/gremlins.json", gremlins),
    ("*/mutants.out/outcomes.json", cargo_mutants),
    ("build/infection.json", infection),
    ("mutants/**/*.meta", mutmut),
]


def survivors(unit_dir: str, changed: list[str], root: Path = ROOT) -> list[Survivor]:
    """Return the survivors in the changed files, from every report found for the unit."""
    bases = [Path(unit_dir), Path(unit_dir) / "apis", Path(f"{unit_dir}-apis")]
    found = {
        s
        for base in bases
        for pattern, reader in READERS
        for report in sorted((root / base).glob(pattern))
        for s in reader(report, base, root)
    }
    return sorted((s for s in found if s[0] in set(changed)), key=lambda s: (s[0], s[1] or 0, s[2]))


def one_line(text: str) -> str:
    """Show a carriage return or newline as an escape, so mutant text stays on one log line."""
    return text.replace("\r", "\\r").replace("\n", "\\n")


def render(unit_dir: str, found: list[Survivor]) -> str:
    """Return the survivors as a Markdown list, one line each."""
    lines = [f"## Surviving mutants: {unit_dir}", ""]
    for path, line, what in found:
        where = path if line is None else f"{path}:{line}"
        lines.append(f"- `{one_line(where)}` {one_line(what)}")
    lines += [] if found else ["None."]
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> None:
    """Print the survivors in the changed files, or in the whole unit."""
    sys.stdout.write(render(argv[0], survivors(argv[0], argv[1:])))


if __name__ == "__main__":
    main(sys.argv[1:])
