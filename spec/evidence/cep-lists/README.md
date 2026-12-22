# CEP lists: comparison only

These lists are not a basis of `spec/data/cep-ranges.json` (DEC-151). None of their files is kept in this repo. Each one is linked from `spec/catalog/sources.json` (commit, fetch date, sha256) and `spec/evidence/index.json`.

Only `crosscheck.json` is kept here: one CEP per state, from official site pages (search results, not fetched or archived). Each CEP lands in the settled range of its state (R19 in `spec/domains/cep`).

## Comparison with the derived table

A list covers a block when all 1,000 CEPs of the block lie inside one of its ranges. kennyaires gives a city range from `initial_cep` to `end_cep`, and its block starts one below `initial_cep`. Counts are blocks, checked against the settled blocks of `spec/data/cep-ranges.json` (98,331 blocks).

| List | Licence | Blocks covered | Agree | Disagree | Settled blocks not covered |
|---|---|---|---|---|---|
| brazilian-utils, `CEP_RANGES` | MIT | 98,900 | 98,231 | 0 | 100 (RO, 78900 to 78999) |
| massa-br, UFS table | MIT | 98,390 | 97,331 | 403 (GO where the table says DF, 73001 to 73403) | 597 |
| kennyaires, city ranges | MIT | 96,156 | 95,541 | 0 | 2,790 |

- These counts were reproduced on 2026-12-22 from the copies at the pinned commits. The copies were then removed. A figure of 85,134 agreeing blocks for kennyaires, given in review, did not reproduce under any coverage rule we tried.
- The copies are not kept because they share the tamnil gist numbers, which have no licence. Of the rows we checked, 30 of 30 state rows in brazilian-utils equal a gist row, 25 of 27 in massa-br (the other two are GO 72800000 to 76799999 and RR 69300000 to 69389999), and 6,056 of 6,208 city rows in kennyaires equal a gist row on UF, start and end.
- To reproduce: fetch each file at the commit in `spec/catalog/sources.json`, check its sha256 against `spec/evidence/index.json`, and apply the rule above.
