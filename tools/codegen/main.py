"""Regenerate every generated file from the spec.

Writes spec/cases/<domain>.json and runs each backend in langs/ that
exists. A backend is a module with `render(domains) -> dict[path, text]`; paths
are relative to the repo root. Generated text starts with a GENERATED header.

Usage: python3 -E -s -m tools.codegen.main (from the repo root)
"""

import importlib
import json
import logging
import subprocess
import sys
from pathlib import Path

from tools.codegen import model

HERE = Path(__file__).resolve().parent
log = logging.getLogger(__name__)

HEADER = model.HEADER


WRITTEN: set[Path] = set()


def write(path: Path, text: str) -> None:
    """Write a generated file if its text changed, and remember that this run wrote it."""
    WRITTEN.add(path.resolve())
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists() or path.read_text() != text:
        path.write_text(text)


def remove_stale() -> None:
    """Delete tracked generated files that no backend wrote this run (a function left the model)."""
    out = subprocess.run(
        ["git", "grep", "-l", "-F", HEADER], cwd=model.ROOT, capture_output=True, text=True, check=False
    )
    for rel in out.stdout.splitlines():
        p = (model.ROOT / rel).resolve()
        if p not in WRITTEN and not p.is_relative_to(HERE):
            p.unlink()


def main() -> None:
    """Write the cases, run every backend, then delete the generated files no backend wrote."""
    domains = model.load()
    for d in domains:
        mine = {f.id for f in d.functions}
        cases = [c for c in model.cases(d.id) if not d.split or c["fn"] in mine]
        doc = {"$comment": HEADER, "domain": d.id, "package": d.package, "cases": cases}
        write(model.ROOT / "spec/cases" / f"{d.case_file}.json", json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
    failed: list[str] = []
    for backend in sorted((HERE / "langs").glob("*.py")):
        if backend.name.startswith("_"):
            continue
        mod = importlib.import_module(f"tools.codegen.langs.{backend.stem}")
        try:
            rendered = mod.render(domains)
        except (SystemExit, Exception) as e:  # one broken backend must not block the others
            log.exception("backend %s failed", backend.stem)
            failed.append(f"{backend.stem}: {e}")
            continue
        for rel, text in rendered.items():
            write(model.ROOT / rel, text)
    if failed:
        msg = "backends failed (stale files kept):\n" + "\n".join(failed)
        sys.exit(msg)
    remove_stale()


if __name__ == "__main__":
    main()
