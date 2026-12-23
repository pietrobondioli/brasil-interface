"""Write the docs site data, docs/src/data/generated/*.json, from the spec.

The data joins every area, so it is not committed (two pull requests that add areas would both change it).
The docs unit writes it before it checks, tests or builds the site (docs/Makefile, `data`).

Usage: python3 -E -s -m tools.codegen.site_data (from the repo root)
"""

from tools.codegen import main, model
from tools.codegen.langs import docs


def run() -> None:
    """Write every site data file."""
    for rel, text in docs.site_data(model.load()).items():
        main.write(model.ROOT / rel, text)


if __name__ == "__main__":
    run()
