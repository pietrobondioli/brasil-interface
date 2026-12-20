"""Every model function has a PT-BR and an EN page, and each index exists. Stdlib only."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools/codegen"))
import model  # noqa: E402

SITE = HERE / "src/content/docs"


def main() -> int:
    missing = [p for p in ("index.md", "en/index.md") if not (SITE / p).exists()]
    for d in model.load():
        for fn in d.functions:
            for rel in (f"funcoes/{d.id}/{fn.op}.md", f"en/functions/{d.id}/{fn.op}.md"):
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
