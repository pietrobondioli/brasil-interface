# CEP and state totals from Receita Federal CNPJ and DATASUS CNES (DEC-151)

These files are the basis of `spec/data/cepRanges.json`. They hold totals only: one row per CEP block (first five digits of a CEP) and state. No rows, company names or addresses are committed.

## Files

| File | What it is | Rows |
|---|---|---|
| `estabelecimentos1-2026-12.csv` | Receita Federal, CNPJ open data, `Estabelecimentos1.zip`, folder 2026-12 (file dated 2026-12-13). Fields 19 (CEP) and 20 (UF). sha256 `1fe1f3991a319e81ba7fbe0f01931b5b3d1956737391d9aae85ba3193fb3fd2b` | 4,539,203 establishments in 24,995 block-state pairs |
| `cnes-estabelecimentos-202611.csv` | DATASUS, CNES `BASE_DE_DADOS_CNES_202611.ZIP` (751,666,022 bytes, sha256 `195da42e5fc708ce6939f6d939d79a26f2dfec8d3824a8ae6105a4bd49695e44`), table `tbEstabelecimento202611.csv`. `CO_CEP` for the CEP, first two digits of `CO_UNIDADE` for the UF | 647,252 establishments in 20,490 block-state pairs |
| `receita-dados-publicos-cnpj.html` | Archived Receita page for the CNPJ open data (sha256 `b8e53420e72433dccfa1c9cf8c42516878edb2402df9f9707eaf00047959989c`) | page |

## Counts

These raw counts were made with awk from the raw downloads on 2026-12-22 (UTC). The Receita zip was downloaded at 16:34 to 16:39 and hashed at 16:39. The CNES zip was downloaded in eight FTP byte ranges between 16:37 and 17:03, then assembled and hashed at 17:03. The raw zips are not in the repo, so these counts are not reproducible from the repo.

- Receita: 4,753,435 rows. 4,539,206 have an 8-digit CEP and a two-letter UF. Three have UF `EX` (outside Brazil) and are left out of the totals. 214,229 have no valid CEP and are left out. All 27 states are present.
- CNES: 647,408 rows. 647,252 have an 8-digit CEP and a state UF. 156 have a UF code that is not a state and are left out.

The committed totals do reproduce from the CSVs: Receita 4,539,203 rows over 24,995 block-state pairs, CNES 647,252 rows over 20,490 pairs.

## Method

1. A block is the first five digits of a CEP: 1,000 CEPs.
2. A block has a state when its top state has at least 5 rows and at least 95% of the block's rows. **5 rows and 95% are our choice.** They are not from any source.
3. Consecutive blocks of one state form a range. A gap between two blocks of the same state is closed. A gap between two different states stays unsettled.
4. Stability. The same rule at 3 rows and at 10 rows (95% kept) changes the state of some blocks:
   - At 3 rows, 27 blocks change: ES 29981 to 29985 (none to ES), CE 63971 to 63982 (none to CE), GO 72981 to 72990 (none to GO).
   - At 10 rows, 131 blocks change: SP 19991 to 19999 (SP to none), DF 72774 to 72799 (DF to none), DF 73404 to 73499 (DF to none). GO does not change at 10 rows.
   - These 158 blocks are unsupported, unless CNES settles the block on its own with the same 5-row, 95% rule. Only block 72982 (GO, 5 CNES rows) passes. Gaps do not close across these blocks.
5. Block 00000 has no state: its 156 rows spread across 25 states, PE the largest with 18.

## Result

- 32 settled ranges cover all 27 states. AM, DF and RO have two ranges each. GO has three: two, and a third that covers one block (72982, CNES alone).
- Of the 98,331 settled blocks, 21,321 are settled by their own rows (5 rows and 95% in their state). The other 77,010 are settled by gap closure, except block 72982, which CNES settles. Of those 77,010, 73,399 have no Receita rows. The other 3,611 have some, and 72982 is one of them. Three of the 3,611 have one row of another state, and closure gives them the state of their range: 61000 (SP row, CE range), 68983 (AC row, AP range) and 93303 (PR row, RS range).
- 31 unsettled runs stay in `data.cepRanges`, with no state. They are block edges, borders between two states, blocks with too few rows, and the 158 threshold-sensitive blocks. Each run's `note` says "moves with the threshold" when it holds one of the 158 blocks (7 runs).
- CNES agrees with every Receita range it covers: for each settled range CNES has rows of the same state and none of another state.
- The 27 cross-check CEPs in `spec/evidence/cep-lists/crosscheck.json` each land in a settled range of their state.
- Border example: block 72982 has 3 GO rows in Receita, 72984 has 4, 72986 has 4, 72988 has 4, 72989 has 1, and 72990 has 3. Blocks 72981, 72983, 72985 and 72987 have no rows. So 72981 to 72990 has 19 GO rows in total, and none of them reaches 5 rows on its own.

## Licence

- Receita: the archived page footer reads: "Todo o conteúdo deste site está publicado sob a licença Creative Commons Atribuição-SemDerivações 3.0 Não Adaptada" (CC BY-ND 3.0). The licence of the CNPJ files themselves is not confirmed. Credited in `NOTICE`.
- CNES: no licence text found on the DATASUS pages checked. Not confirmed. Credited in `NOTICE`.
- The owner accepted the licence risk on 2026-12-22 (DEC-135).

## Reproduce

`derive(totals(estabelecimentos1-2026-12.csv), totals(cnes-estabelecimentos-202611.csv))` in `scripts/test_cep_ranges.py` gives the rows of `spec/data/cepRanges.json`. The tests check that they match, that CNES contradicts no settled range, and the 158-block count.
