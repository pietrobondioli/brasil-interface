"""Tests for split_areas: each joined file splits per area, the text survives, and a second run changes nothing."""

import json
from pathlib import Path

import pytest
from split_areas import main

DECISIONS = """# Contract decisions

A change to one is a spec change: update this file, the convention or doc that applies it.

## Scope

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-2 | Two | Other | Because |
| DEC-10 | Ten | Other | Because |

## Source gaps (they block an `official` label)

| Gap | Affects | Next step |
|---|---|---|
| Receita text | `cpf.*` | Read it |
| Nothing named | all | Find one |
"""

PRESETS = """import type { Locale } from './catalog';

const PIX = '000201';

const CHIP_LABELS: Record<Locale, Record<string, string>> = {};

export function getPresets(domain: string, op: string, locale: Locale = 'pt-BR'): PresetChip[] {
  const c = CHIP_LABELS[locale];
  const table: Record<string, PresetChip[]> = {
    'cpf.isValid': [
      { label: c.masked ?? 'Masked', patch: { value: '1' } },
    ],
    'cnpj.format': [{ label: '12.abc.345', patch: { value: PIX } }],
  };
  return table[`${domain}.${op}`] ?? [];
}
"""

INDEX = """export * as cpf from "./domains/cpf.js";
export * as bank from "./domains/bank.js";
export { BrasilInterfaceError } from "./errors.js";
"""


RUBY = """require_relative "brasil_interface/wire"
require_relative "brasil_interface/pis"
require_relative "brasil_interface/cpf"

module BrasilInterface; end
"""


def tree(root: Path) -> dict[str, str]:
    """Return every file under root by relative path."""
    return {p.relative_to(root).as_posix(): p.read_text() for p in sorted(root.rglob("*")) if p.is_file()}


def make(root: Path) -> None:
    """Write a whole (unsplit) copy of every file split_areas splits."""
    files = {
        "spec/catalog/catalog.json": json.dumps(
            {
                "specVersion": "0.1.0",
                "functions": [
                    {"id": "cpf.isValid", "domain": "cpf"},
                    {"id": "bank.list", "domain": "bank"},
                    {"id": "cpf.format", "domain": "cpf"},
                ],
                "dataTables": [{"id": "data.banks"}],
                "mcpTools": [],
            }
        ),
        "spec/DECISIONS.md": DECISIONS,
        "docs/src/lib/runner-presets.ts": PRESETS,
        "packages/ts/src/index.ts": INDEX,
        "packages/python/pyproject.toml": '[x]\n"src/brasil_interface/{pis,cpf}.py" = ["A001"]\n',
        "packages/ruby/lib/brasil_interface.rb": RUBY,
    }
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text)


def test_splits_every_file_per_area_and_keeps_the_text(tmp_path: Path) -> None:
    make(tmp_path)
    main(tmp_path)
    out = tree(tmp_path)
    assert json.loads(out["spec/catalog/catalog.json"]) == {"specVersion": "0.1.0", "mcpTools": []}
    assert [f["id"] for f in json.loads(out["spec/catalog/functions/cpf.json"])] == ["cpf.isValid", "cpf.format"]
    assert json.loads(out["spec/catalog/data-tables/banks.json"]) == {"id": "data.banks"}
    assert out["spec/decisions/DEC-10.md"].splitlines() == [
        "## Scope",
        "",
        "| # | Decision | Rejected alternative | Why |",
        "|---|---|---|---|",
        "| DEC-10 | Ten | Other | Because |",
    ]
    assert out["spec/decisions/source-gaps/cpf.md"].endswith("| Receita text | `cpf.*` | Read it |\n")
    assert "| Nothing named | all | Find one |" in out["spec/decisions/source-gaps/general.md"]
    assert "DEC-2 |" not in out["spec/DECISIONS.md"]
    assert "update its file in `decisions/`" in out["spec/DECISIONS.md"]
    assert "c.masked" in out["docs/src/lib/presets/cpf.ts"]
    assert "export default (_c: Record<string, string>)" in out["docs/src/lib/presets/cnpj.ts"]
    assert "import.meta.glob" in out["docs/src/lib/runner-presets.ts"]
    assert "export const PIX = '000201';" in out["docs/src/lib/runner-presets.ts"]
    assert out["docs/src/lib/presets/cnpj.ts"].startswith("import { type PresetChip, PIX } from '../runner-presets';")
    assert out["docs/src/lib/presets/cpf.ts"].startswith("import type { PresetChip } from '../runner-presets';")
    assert out["packages/ts/src/index.ts"].splitlines()[:2] == [
        'export * as bank from "./domains/bank.js";',
        'export * as cpf from "./domains/cpf.js";',
    ]

    assert out["packages/python/pyproject.toml"].splitlines()[1:] == [
        '"src/brasil_interface/cpf.py" = ["A001"]',
        '"src/brasil_interface/pis.py" = ["A001"]',
    ]
    assert out["packages/ruby/lib/brasil_interface.rb"].splitlines()[1:3] == [
        'require_relative "brasil_interface/cpf"',
        'require_relative "brasil_interface/pis"',
    ]


def test_a_second_run_changes_nothing(tmp_path: Path) -> None:
    make(tmp_path)
    main(tmp_path)
    first = tree(tmp_path)
    main(tmp_path)
    assert tree(tmp_path) == first


def test_a_whole_file_again_replaces_its_split_files(tmp_path: Path) -> None:
    make(tmp_path)
    main(tmp_path)
    (tmp_path / "spec/catalog/functions/gone.json").write_text("[]\n")
    make(tmp_path)
    main(tmp_path)
    assert "spec/catalog/functions/gone.json" not in tree(tmp_path)


@pytest.mark.parametrize("name", ["DEC-99.md", "DEC-2.md", "source-gaps/cpf.md"])
def test_a_decision_file_that_differs_or_is_extra_stops_the_split(tmp_path: Path, name: str) -> None:
    make(tmp_path)
    main(tmp_path)
    (tmp_path / "spec/decisions" / name).write_text("edited\n")
    make(tmp_path)
    with pytest.raises(SystemExit) as stop:
        main(tmp_path)
    assert f"spec/decisions/{name}" in str(stop.value)
    assert (tmp_path / "spec/decisions" / name).read_text() == "edited\n"
    assert (tmp_path / "spec/DECISIONS.md").read_text() == DECISIONS


def test_a_line_a_union_merge_left_twice_is_kept_once(tmp_path: Path) -> None:
    make(tmp_path)
    main(tmp_path)
    lists = ("packages/ts/src/index.ts", "packages/ruby/lib/brasil_interface.rb", "packages/python/pyproject.toml")
    for rel in lists:
        lines = (tmp_path / rel).read_text().splitlines()
        i = next(i for i, x in enumerate(lines) if "cpf" in x)
        (tmp_path / rel).write_text("\n".join([*lines[: i + 1], *lines[i:]]) + "\n")
    main(tmp_path)
    out = tree(tmp_path)
    for rel in lists:
        assert sum("cpf" in x for x in out[rel].splitlines()) == 1
