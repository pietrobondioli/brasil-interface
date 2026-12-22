# CEP lists: comparison only

These lists are not a basis of `spec/data/cep-ranges.json` (DEC-151). None of their files is kept in this repo. Each one is linked from `spec/catalog/sources.json` (commit, fetch date, sha256) and `spec/evidence/index.json`. The copies were removed in afd9241 and remain in git history.

Only `crosscheck.json` is kept here: one CEP per state, from official site pages (search results, not fetched or archived). Each CEP lands in the settled range of its state (R19 in `spec/domains/cep`).

## Comparison with the derived table

- kennyaires (MIT, city ranges): a block is covered when all 1,000 of its CEPs lie inside one city range, from `initial_cep` to `end_cep`. On that strict rule, 95,032 covered blocks agree with the table and none disagree. The figure comes from the file at commit 33b75f9 (`spec/evidence/cep-lists/kennyaires-faixas-de-cep.jsonl.txt`, sha256 3117d0fbebf5f0a4e6e251afbf61be26554e769b6223b4575bafc8226bb88305).
