"""Validate spec JSON files against spec/schema/*.schema.json.

Usage: python3 -I spec/tools/schemas.py
Needs the `jsonschema` package (CI installs a pinned version). Everything else in spec/tools is stdlib only.
"""

import json
import sys
from pathlib import Path
from typing import Any

import jsonschema
from referencing import Registry, Resource

sys.path.insert(0, str(Path(__file__).resolve().parent))  # -I leaves the script dir out
import catalog

SPEC = Path(__file__).resolve().parents[2] / "spec"
TARGETS: list[tuple[str, list[Path]]] = [
    ("catalog.schema.json", [SPEC / "catalog/catalog.json"]),  # joined with its area and table files (catalog.py)
    (
        "contract.schema.json",
        sorted(SPEC.glob("interface/examples/*.json")) + sorted(SPEC.glob("domains/*/contract.json")),
    ),
    ("data.schema.json", sorted(SPEC.glob("data/*.json"))),
    ("fixture.schema.json", sorted(SPEC.glob("domains/*/fixtures/*.json"))),
]


def main() -> None:
    """Validate every target file against its schema, then print the file and error counts."""
    schemas: dict[str, Any] = {p.name: json.loads(p.read_text()) for p in (SPEC / "schema").glob("*.schema.json")}
    resources: list[tuple[str, Resource[Any]]] = [(name, Resource.from_contents(s)) for name, s in schemas.items()]
    registry: Registry[Any] = Registry[Any]().with_resources(resources)
    errs = n = 0
    for name, files in TARGETS:
        # jsonschema's overloads make iter_errors partly unknown to pyright, so the validator stays Any.
        validator: Any = jsonschema.Draft202012Validator(schemas[name], registry=registry)
        for f in files:
            n += 1
            for e in validator.iter_errors(catalog.load() if f == catalog.CATALOG else json.loads(f.read_text())):
                errs += 1
                sys.stderr.write(f"error: {f.relative_to(SPEC.parent)} {e.json_path}: {e.message[:200]}\n")
    sys.stdout.write(f"{n} files, {errs} errors\n")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
