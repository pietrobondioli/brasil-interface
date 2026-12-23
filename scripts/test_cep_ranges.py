"""Checks spec/data/cep-ranges.json against the Receita CNPJ and CNES totals (DEC-151).

The table is derived from the committed totals per CEP block and state. CNES is a
second source: it must not contradict any settled range, and it alone may settle a
block whose state moves with the threshold.
"""

import collections
import csv
import itertools
import json
from pathlib import Path
from typing import NamedTuple

import pytest

ROOT = Path(__file__).resolve().parent.parent
EVID = ROOT / "spec/evidence/cep-receita"
DATA = ROOT / "spec/data/cep-ranges.json"
CROSS = ROOT / "spec/evidence/cep-lists/crosscheck.json"
MIN_ROWS = 5  # our choice (DEC-151); 3 and 10 only test stability
SHARE = 0.95
STABILITY_ROWS = (3, 10)
UFS = {
    "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA",
    "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO",
}  # fmt: skip
Totals = dict[int, dict[str, int]]
Row = list[str]


class Table(NamedTuple):
    rows: list[dict[str, str]]
    raw: list[Row]


def totals(path: Path) -> Totals:
    out: Totals = collections.defaultdict(dict)
    with path.open(newline="") as f:
        for row in csv.DictReader(f):
            out[int(row["cep_block"])][row["uf"]] = int(row["rows"])
    return out


def dominant(counts: dict[str, int], min_rows: int = MIN_ROWS) -> str | None:
    total = sum(counts.values())
    uf, n = max(counts.items(), key=lambda kv: kv[1])
    return uf if total >= min_rows and n >= SHARE * total else None


def owners(receita: Totals, min_rows: int) -> list[str | None]:
    """Give the state of each block at one threshold, with gaps closed between blocks of one state."""
    owner: list[str | None] = [None] * 100000
    known = sorted((b, uf) for b, c in receita.items() if (uf := dominant(c, min_rows)))
    for b, uf in known:
        owner[b] = uf
    for (a, ua), (b, ub) in itertools.pairwise(known):
        if ua == ub:
            for i in range(a + 1, b):
                owner[i] = ua
    return owner


def unstable(receita: Totals) -> set[int]:
    """Give the blocks whose state changes when the threshold is 3 or 10 rows instead of 5."""
    base = owners(receita, MIN_ROWS)
    return {b for m in STABILITY_ROWS for b, uf in enumerate(owners(receita, m)) if uf != base[b]}


def derive(receita: Totals, cnes: Totals) -> list[Row]:
    """Give rows for every block from 01000000 to 99999999: settled runs, then unsettled runs.

    A block that moves with the threshold stays unsupported unless CNES settles it on its
    own, and gaps do not close across such a block.
    """
    moving = unstable(receita)
    known = [(b, uf) for b, c in receita.items() if b not in moving and (uf := dominant(c))]
    known += [(b, uf) for b in moving if b in cnes and (uf := dominant(cnes[b]))]
    known.sort()
    owner: list[str | None] = [None] * 100000
    for b, uf in known:
        owner[b] = uf
    for (a, ua), (b, ub) in itertools.pairwise(known):
        if ua == ub:
            for i in range(a + 1, b):
                if i not in moving:
                    owner[i] = ua
    runs: list[tuple[int, int, str | None]] = []
    for b in range(1000, 100000):
        if runs and runs[-1][2] == owner[b]:
            runs[-1] = (runs[-1][0], b, owner[b])
        else:
            runs.append((b, b, owner[b]))
    rows: list[Row] = []
    for i, (a, b, uf) in enumerate(runs):
        start, end = f"{a * 1000:08d}", f"{b * 1000 + 999:08d}"
        if uf:
            rows.append([start, end, uf, "settled", ""])
            continue
        moves = any(j in moving for j in range(a, b + 1))
        rows.append([start, end, "", "unsettled", unsettled_note(rows, runs[i + 1 :], moves=moves)])
    return rows


def unsettled_note(before: list[Row], after: list[tuple[int, int, str | None]], *, moves: bool) -> str:
    left = next((r[2] for r in reversed(before) if r[2]), None)
    right = next((uf for _, _, uf in after if uf), None)
    note = f"between {left} and {right}" if left and right else "no state on one side"
    return f"moves with the threshold; {note}" if moves else note


@pytest.fixture(scope="module")
def receita() -> Totals:
    return totals(EVID / "estabelecimentos1-2026-12.csv")


@pytest.fixture(scope="module")
def cnes() -> Totals:
    return totals(EVID / "cnes-estabelecimentos-202611.csv")


@pytest.fixture(scope="module")
def table() -> Table:
    doc = json.loads(DATA.read_text())
    raw: list[Row] = doc["rows"]
    return Table([dict(zip(doc["columns"], r, strict=True)) for r in raw], raw)


def test_table_is_derived_from_the_committed_totals(table: Table, receita: Totals, cnes: Totals) -> None:
    assert table.raw == derive(receita, cnes)


def test_threshold_moves_are_158_blocks(receita: Totals) -> None:
    assert len(unstable(receita)) == 158


def test_rows_cover_01000000_to_99999999_without_overlap(table: Table) -> None:
    rows = table.rows
    assert rows[0]["start"] == "01000000"
    assert rows[-1]["end"] == "99999999"
    for prev, nxt in itertools.pairwise(rows):
        assert int(prev["end"]) + 1 == int(nxt["start"]), (prev, nxt)


def test_settled_rows_name_a_known_state_and_unsettled_rows_name_none(table: Table) -> None:
    for r in table.rows:
        if r["status"] == "settled":
            assert r["uf"] in UFS, r
        else:
            assert r["status"] == "unsettled", r
            assert r["uf"] == "", r


def test_every_state_has_a_settled_range(table: Table) -> None:
    assert {r["uf"] for r in table.rows if r["status"] == "settled"} == UFS


def test_cnes_contradicts_no_settled_range(table: Table, cnes: Totals) -> None:
    for r in table.rows:
        if r["status"] != "settled":
            continue
        for b in range(int(r["start"][:5]), int(r["end"][:5]) + 1):
            for uf, n in cnes.get(b, {}).items():
                assert uf == r["uf"], (r, b, uf, n)


def test_every_settled_range_has_cnes_rows_of_its_state(table: Table, cnes: Totals) -> None:
    for r in table.rows:
        if r["status"] != "settled":
            continue
        same = sum(cnes.get(b, {}).get(r["uf"], 0) for b in range(int(r["start"][:5]), int(r["end"][:5]) + 1))
        assert same > 0, r


def test_each_state_has_one_cross_check_cep_in_a_settled_range(table: Table) -> None:
    checks = json.loads(CROSS.read_text())
    assert {c["uf"] for c in checks} == UFS
    for c in checks:
        owners = [r["uf"] for r in table.rows if r["start"] <= c["cep"] <= r["end"]]
        assert owners == [c["uf"]], c
