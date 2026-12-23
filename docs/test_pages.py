"""Every model function has PT-BR, EN and ES MDX pages, guides, playground, and JSON data. Stdlib only."""

import json
import sys
from pathlib import Path

from tools.codegen import model

HERE = Path(__file__).resolve().parent
SITE = HERE / "src/content/docs"
DATA = HERE / "src/data/generated"

STATIC_PAGES = (
    "index.mdx",
    "en/index.mdx",
    "es/index.mdx",
    "playground/index.mdx",
    "en/playground/index.mdx",
    "es/playground/index.mdx",
    "cli/index.mdx",
    "en/cli/index.mdx",
    "es/cli/index.mdx",
    "cli/referencia.mdx",
    "en/cli/reference.mdx",
    "es/cli/referencia.mdx",
    "mcp/index.mdx",
    "en/mcp/index.mdx",
    "es/mcp/herramientas.mdx",
    "mcp/ferramentas.mdx",
    "en/mcp/tools.mdx",
    "es/mcp/index.mdx",
)


def main() -> int:
    missing = [p for p in STATIC_PAGES if not (SITE / p).exists()]
    for name in ("catalog.json", "stats.json", "sources.json", "cli-mcp.json"):
        path = DATA / name
        if not path.exists():
            missing.append(f"src/data/generated/{name}")
        else:
            json.loads(path.read_text())
    for d in model.load():
        for fn in d.functions:
            for rel in (
                f"funcoes/{d.id}/{fn.op}.mdx",
                f"en/functions/{d.id}/{fn.op}.mdx",
                f"es/funciones/{d.id}/{fn.op}.mdx",
            ):
                page = SITE / rel
                if not page.exists() or f'title: "{fn.id}"' not in page.read_text():
                    missing.append(rel)
    runner = (HERE / "src/lib/runner.ts").read_text(encoding="utf-8")
    for d in model.load():
        if d.id != "date":
            continue
        for fn in d.functions:
            if f"case '{fn.id}':" not in runner:
                missing.append(f"runner.ts has no case for {fn.id}, so its Run widget fails")
    for rel in missing:
        print(f"missing or wrong page: {rel}")
    if not missing:
        print("ok: every function has PT-BR, EN and ES pages, guides, playground, and JSON data")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
