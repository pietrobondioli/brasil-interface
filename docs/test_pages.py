"""Every model function has a PT-BR and an EN MDX page, indexes, and generated JSON data. Stdlib only."""

import json
import sys
from pathlib import Path

from tools.codegen import model

HERE = Path(__file__).resolve().parent
SITE = HERE / "src/content/docs"
DATA = HERE / "src/data/generated"


def main() -> int:
    missing = [p for p in ("index.mdx", "en/index.mdx") if not (SITE / p).exists()]
    for name in ("catalog.json", "stats.json", "sources.json"):
        path = DATA / name
        if not path.exists():
            missing.append(f"src/data/generated/{name}")
        else:
            json.loads(path.read_text())
    for d in model.load():
        for fn in d.functions:
            for rel in (f"funcoes/{d.id}/{fn.op}.mdx", f"en/functions/{d.id}/{fn.op}.mdx"):
                page = SITE / rel
                if not page.exists() or f'title: "{fn.id}"' not in page.read_text():
                    missing.append(rel)
    for rel in missing:
        print(f"missing or wrong page: {rel}")
    if not missing:
        print("ok: every function has a PT-BR and an EN page")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
