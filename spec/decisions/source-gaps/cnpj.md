## Source gaps (they block an `official` label)

| Gap | Affects | Next step |
|---|---|---|
| Remainder 0 for CNPJ: the FAQ formula gives 11, not a digit; only r = 1 → 0 is shown by an example | `cnpj.*` | Ask Receita or read IN RFB 2.229/2024 |
| FAQ example `AA.345.678/0003-29` is printed, but our formula gives `-86`. Ex2 and Ex3 agree with the formula. The saved PDF has a text layer (`pdftotext`, checked 2026-12-24) | `cnpj` cases | Ask Receita whether Ex1 is a printing error |
