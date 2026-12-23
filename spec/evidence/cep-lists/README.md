# CEP lists: comparison only

These lists are not a basis of `spec/data/cep-ranges.json` (DEC-151). None of their files is kept in this repo. Each one is linked from `spec/catalog/sources.json` (commit, fetch date, sha256) and `spec/evidence/index.json`. The copies were removed in afd9241 and remain in git history at 33b75f9.

Only `crosscheck.json` is kept here: one CEP per state, from official site pages (search results, not fetched or archived). Each CEP lands in the settled range of its state (R19 in `spec/domains/cep`).

## Comparison with the derived table

Rule, the same for every list: a block is covered when all 1,000 of its CEPs lie inside one range of the list, with the range's start and end as the list gives them. "Settled" means a block of the table with a state (98,331 blocks).

| List (URL at the pinned commit) | sha256 of the file | Covered | Agree | Disagree | Settled, not covered |
|---|---|---|---|---|---|
| brazilian-utils, `src/_internals/constants/cep-ranges.ts` at `0f0f9a1` (MIT) | `a80bbcebe2acf4fbe62efafb87ba49624e5ba50c7917c2b65dda1ba2ffab6a9` | 98,900 | 98,231 | 0 | 100 |
| massa-br, `index.js` at `af5c55c` (MIT) | `120b58792acead064a7c6ae4f3ff0e6952ba41477c491321049dc57e1081b709` | 98,390 | 97,331 | 403 | 597 |
| kennyaires, `faixas-de-cep.jl` at `161bb86` (MIT) | `3117d0fbebf5f0a4e6e251afbf61be26554e769b6223b4575bafc8226bb88305` | 95,626 | 95,032 | 0 | 3,299 |

- kennyaires uses `initial_cep` as the start of each city range. Under the rule above it has 95,626 covered blocks, 95,032 agree and none disagree.
- massa-br disagrees on 403 blocks, 73001 to 73403. Its GO range, 72800000 to 76799999, covers them, so it reads GO where the table says DF. The table says DF because the Receita rows in those blocks are all DF (6,755 rows), and so are the CNES rows (515 rows). No GO row sits in those blocks.
- The copies behind these counts are not kept here. brazilian-utils and massa-br were counted from copies that have no clear licence origin. The kennyaires copy is comparison only. To reproduce a count, `git show 33b75f9:spec/evidence/cep-lists/<file>` gives the copy, and its sha256 must match the table above.
