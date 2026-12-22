# CEP lists: comparison only

These MIT lists are not a basis of `spec/data/cep-ranges.json` (DEC-151). They share one origin, the tamnil gist, which has no licence, so they cannot carry the table. The table comes from the Receita CNPJ and CNES totals in `spec/evidence/cep-receita/`.

- Comparison: the lists agree with the derived table on all 98,231 blocks that both settle, and disagree on none. They have no block for 78900 to 78999 (RO), which the data settles.
- Not bundled: the tamnil gist `ceps.csv`, and the copy of it inside go-xutils `cep_const.go`. Their URLs, fetch date and sha256 are in `spec/catalog/sources.json` and `spec/evidence/index.json`.
- Lineage: cep-brazilian-utils cites the gist as its basis, and cep-massa-br matches the gist numbers except the omissions noted in the lists themselves.
- `crosscheck.json`: one CEP per state, from official site pages (search results, not fetched or archived). Each CEP lands in the settled range of its state (R19 in `spec/domains/cep`).
