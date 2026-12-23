## Normalisation

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-77 | Accent and case folding uses an explicit table of Portuguese letters (`á à â ã ä ç é ê í ó ô õ ú ü` and upper case) plus locale-free simple case mapping; no Unicode normalisation (C-NORM-10) | NFD and drop the combining marks | No Unicode data in 10 runtimes and the Lean model, the same reason as DEC-12. Decomposed input is rare in Brazilian forms |
