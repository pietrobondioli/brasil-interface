"""Split the hand-written files that join every area into one file per area.

Two pull requests that add different areas then do not edit the same file.

Safe to run again: a file already split is left alone, and a file that came back whole (after taking main's
version in a merge) is split again, replacing the per-area files it owns. Decision files are the exception:
when one already there differs from the whole DECISIONS.md or is not in it, the script stops with the list and
writes no decision file, so a decision is never deleted or reverted.

- spec/catalog/catalog.json: functions to spec/catalog/functions/<area>.json, data tables to
  spec/catalog/data-tables/<name>.json. catalog.json keeps the versions, CLI commands and MCP tools.
- spec/DECISIONS.md: each DEC row to spec/decisions/DEC-<n>.md, each source gap to
  spec/decisions/source-gaps/<area>.md. DECISIONS.md keeps only its introduction.
- docs/src/lib/runner-presets.ts: the preset table to docs/src/lib/presets/<area>.ts, loaded with
  import.meta.glob.
- packages/ts/src/index.ts: the domain exports sorted, one per line.
- packages/python/pyproject.toml: the per-file ignore that names every domain, one line per domain.
- packages/ruby/lib/brasil_interface.rb: the domain requires sorted.

Usage: python3 -I scripts/split_areas.py (from anywhere)
"""

import json
import re
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent


def write(path: Path, text: str) -> bool:
    """Write text when it differs, and tell whether it did."""
    if path.exists() and path.read_text() == text:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return True


def replace_dir(folder: Path, pattern: str, files: dict[str, str]) -> None:
    """Make FOLDER hold exactly FILES among the names that match PATTERN."""
    for old in folder.glob(pattern):
        if old.name not in files:
            old.unlink()
    for name, text in files.items():
        write(folder / name, text)


def clashes(root: Path, folder: str, pattern: str, files: dict[str, str]) -> list[str]:
    """Return the files in FOLDER matching PATTERN that FILES would change or drop."""
    return [
        str(p.relative_to(root)) for p in sorted((root / folder).glob(pattern)) if files.get(p.name) != p.read_text()
    ]


def dump(value: object, indent: int = 2) -> str:
    """Return JSON as the spec writes it.

    catalog.json keeps its 1-space indent. The area and table files use 2, which also keeps a source id that ends
    in `-api` from looking like an API key to gitleaks.
    """
    return json.dumps(value, ensure_ascii=False, indent=indent) + "\n"


def split_catalog(root: Path) -> bool:
    """Move functions and data tables out of catalog.json, one file per area and per table."""
    path = root / "spec/catalog/catalog.json"
    cat: dict[str, Any] = json.loads(path.read_text())
    if "functions" not in cat and "dataTables" not in cat:
        return False
    areas: dict[str, list[Any]] = {}
    for f in cat.pop("functions", []):
        areas.setdefault(f["domain"], []).append(f)
    replace_dir(root / "spec/catalog/functions", "*.json", {f"{d}.json": dump(fs) for d, fs in areas.items()})
    tables = {f"{t['id'].removeprefix('data.')}.json": dump(t) for t in cat.pop("dataTables", [])}
    replace_dir(root / "spec/catalog/data-tables", "*.json", tables)
    return write(path, dump(cat, indent=1))


DEC_ROW = re.compile(r"^\| (DEC-\d+) \|")
AREA = re.compile(r"`([a-zA-Z0-9]+)")
HEADER_ROWS = 2  # a table header and its rule line


def split_decisions(root: Path) -> bool:
    """Move each DEC row to its own file and the source gaps to one file per area, keeping the text."""
    path = root / "spec/DECISIONS.md"
    lines = path.read_text().splitlines()
    if not any(DEC_ROW.match(x) for x in lines):
        return False
    first = next(i for i, x in enumerate(lines) if x.startswith("## "))
    decisions: dict[str, str] = {}
    gaps: dict[str, list[str]] = {}
    section, head = "", list[str]()
    for line in lines[first:]:
        if line.startswith("## "):
            section, head = line, list[str]()
        elif line.startswith("|") and len(head) < HEADER_ROWS and not DEC_ROW.match(line):
            head.append(line)
        elif m := DEC_ROW.match(line):
            decisions[f"{m[1]}.md"] = "\n".join([section, "", *head, line, ""])
        elif line.startswith("|"):
            area = AREA.search(line.split("|")[2])
            gaps.setdefault(area[1] if area else "general", [section, "", *head]).append(line)
    folders = {
        "spec/decisions": decisions,
        "spec/decisions/source-gaps": {f"{a}.md": "\n".join([*g, ""]) for a, g in gaps.items()},
    }
    clash = [c for folder, files in folders.items() for c in clashes(root, folder, "*.md", files)]
    if clash:
        sys.exit(
            "split_decisions: these decision files differ from spec/DECISIONS.md or are not in it, so no decision"
            " file was written. Check each; delete it if DECISIONS.md is right, then run again:\n  "
            + "\n  ".join(clash)
        )
    for folder, files in folders.items():
        for name, text in files.items():
            write(root / folder / name, text)
    intro = [x.replace("update this file,", "update its file in `decisions/`,") for x in lines[:first]]
    return write(path, "\n".join([*intro, *INTRO]) + "\n")


INTRO = [
    "## Where the decisions are",
    "",
    "Each decision is one file, `decisions/DEC-<n>.md`, named by its id: the folder is the list. Each file keeps",
    "the section it belongs to and its table row (the decision, the alternative it rejects and the reason).",
    "Source gaps, which block an `official` label, are in `decisions/source-gaps/<area>.md`.",
    "",
    "A new decision takes the next free number on main. If another pull request takes the same number first,",
    "both add the same file and git reports a conflict on it: take the next free number and update its",
    "references.",
]

PRESET_TABLE = "  const table: Record<string, PresetChip[]> = {"
PRESET_KEY = re.compile(r"^    '([a-zA-Z0-9]+)\.[a-zA-Z0-9]+': ")
PRESET_LOOKUP = [
    "  const table: Record<string, PresetChip[]> = Object.assign(",
    "    {},",
    "    ...Object.values(AREAS).map((area) => area(c)),",
    "  );",
]
PRESET_GLOB = [
    "/** The presets of each area, one file per area in ./presets (split by scripts/split_areas.py). */",
    "const AREAS = import.meta.glob<(c: Record<string, string>) => Record<string, PresetChip[]>>(",
    "  './presets/*.ts',",
    "  { eager: true, import: 'default' },",
    ");",
    "",
]


LABELS = re.compile(r"(?<![\w.'])c\.")
CONSTANT = re.compile(r"^(?:export )?const ([A-Z][A-Z0-9_]*) =", re.MULTILINE)


def preset_file(entries: list[str], constants: list[str]) -> str:
    """Return one area's presets module; `c` holds the chip labels of the locale."""
    c = "c" if any(LABELS.search(x) for x in entries) else "_c"
    used = [k for k in constants if any(re.search(rf"\b{k}\b", x) for x in entries)]
    head = f"import {{ type PresetChip, {', '.join(used)} }}" if used else "import type { PresetChip }"
    return "\n".join(
        [
            f"{head} from '../runner-presets';",
            "",
            f"export default ({c}: Record<string, string>): Record<string, PresetChip[]> => ({{",
            *(x[2:] for x in entries),
            "});",
            "",
        ]
    )


def split_presets(root: Path) -> bool:
    """Move the playground preset table to one module per area."""
    path = root / "docs/src/lib/runner-presets.ts"
    lines = path.read_text().splitlines()
    if PRESET_TABLE not in lines:
        return False
    start = lines.index(PRESET_TABLE)
    end = lines.index("  };", start)
    areas: dict[str, list[str]] = {}
    area = ""
    for line in lines[start + 1 : end]:
        if m := PRESET_KEY.match(line):
            area = m[1]
        areas.setdefault(area, []).append(line)
    constants = [k for k in CONSTANT.findall("\n".join(lines)) if k != "DEFAULT_INPUT"]
    files = {f"{a}.ts": preset_file(e, constants) for a, e in areas.items()}
    replace_dir(root / "docs/src/lib/presets", "*.ts", files)
    lines = [f"export {x}" if any(x.startswith(f"const {k} =") for k in constants) else x for x in lines]
    fn = next(i for i, x in enumerate(lines) if x.startswith("export function getPresets("))
    out = [*lines[:fn], *PRESET_GLOB, *lines[fn:start], *PRESET_LOOKUP, *lines[end + 1 :]]
    return write(path, "\n".join(out) + "\n")


TS_EXPORT = re.compile(r'^export \* as (\w+) from "\./domains/\w+\.js";$')


def gather(lines: list[str], keep: Callable[[str], bool], key: Callable[[str], str]) -> list[str]:
    """Put the KEEP lines, sorted by KEY and without repeats, where the first one was, and drop the rest.

    A union merge (.gitattributes) can leave a line twice or out of order; this puts the list right again.
    """
    idx = [i for i, x in enumerate(lines) if keep(x)]
    if not idx:
        return lines
    block = sorted(set(lines[i] for i in idx), key=key)
    rest = [x for i, x in enumerate(lines) if i not in set(idx)]
    return [*rest[: idx[0]], *block, *rest[idx[0] :]]


def sort_ts_index(root: Path) -> bool:
    """Sort the domain exports of the TypeScript entry, so a new domain lands at its own line."""
    path = root / "packages/ts/src/index.ts"
    lines = gather(path.read_text().splitlines(), lambda x: bool(TS_EXPORT.match(x)), lambda x: x.split()[3])
    return write(path, "\n".join(lines) + "\n")


PY_IGNORE = re.compile(r'^"src/brasil_interface/\{([a-z0-9_,]+)\}\.py" = (\[.*\])$')


PY_ONE = re.compile(r'^"src/brasil_interface/[a-z0-9_]+\.py" = ')


def split_python_ignores(root: Path) -> bool:
    """Write the Python per-file ignore that lists every domain as one line per domain, sorted."""
    path = root / "packages/python/pyproject.toml"
    out: list[str] = []
    for line in path.read_text().splitlines():
        m = PY_IGNORE.match(line)
        out += [f'"src/brasil_interface/{d}.py" = {m[2]}' for d in sorted(m[1].split(","))] if m else [line]
    out = gather(out, lambda x: bool(PY_ONE.match(x)), lambda x: x)
    return write(path, "\n".join(out) + "\n")


RB_DOMAINS_AFTER = 'require_relative "brasil_interface/wire"'


def sort_ruby_requires(root: Path) -> bool:
    """Sort the domain requires of the Ruby entry (the run after the shared helpers end with `wire`)."""
    path = root / "packages/ruby/lib/brasil_interface.rb"
    lines = path.read_text().splitlines()
    if RB_DOMAINS_AFTER not in lines:
        return False
    start = end = lines.index(RB_DOMAINS_AFTER) + 1
    while end < len(lines) and lines[end].startswith("require_relative "):
        end += 1
    lines[start:end] = sorted(set(lines[start:end]))
    return write(path, "\n".join(lines) + "\n")


STEPS: list[Callable[[Path], bool]] = [
    split_catalog,
    split_decisions,
    split_presets,
    sort_ts_index,
    split_python_ignores,
    sort_ruby_requires,
]


def main(root: Path = ROOT) -> None:
    """Run every split and name the ones that changed something."""
    for step in STEPS:
        if step(root):
            sys.stdout.write(f"{step.__name__}: split\n")


if __name__ == "__main__":
    main()
