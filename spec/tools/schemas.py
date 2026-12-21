#!/usr/bin/env python3
"""Validate spec JSON files against spec/schema/*.schema.json.

Usage: python3 -I spec/tools/schemas.py
Needs the `jsonschema` package (CI installs a pinned version). Everything else in spec/tools is stdlib only.
"""
import json
import sys
from pathlib import Path

import jsonschema
from referencing import Registry, Resource

SPEC = Path(__file__).resolve().parents[2] / "spec"
TARGETS = [("catalog.schema.json", [SPEC / "catalog/catalog.json"]),
           ("contract.schema.json", sorted(SPEC.glob("interface/examples/*.json")) + sorted(SPEC.glob("domains/*/contract.json"))),
           ("data.schema.json", sorted(SPEC.glob("data/*.json"))),
           ("fixture.schema.json", sorted(SPEC.glob("domains/*/fixtures/*.json")))]


def main():
    schemas = {p.name: json.loads(p.read_text()) for p in (SPEC / "schema").glob("*.schema.json")}
    registry = Registry().with_resources((name, Resource.from_contents(s)) for name, s in schemas.items())
    errs = n = 0
    for name, files in TARGETS:
        validator = jsonschema.Draft202012Validator(schemas[name], registry=registry)
        for f in files:
            n += 1
            for e in validator.iter_errors(json.loads(f.read_text())):
                errs += 1
                print(f"error: {f.relative_to(SPEC.parent)} {e.json_path}: {e.message[:200]}", file=sys.stderr)
    print(f"{n} files, {errs} errors")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
