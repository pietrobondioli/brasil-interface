## Source gaps (they block an `official` label)

| Gap | Affects | Next step |
|---|---|---|
| Remainder 0 for CNPJ: the FAQ formula gives 11, not a digit; only r = 1 → 0 is shown by an example | `cnpj.*` | Ask Receita or read IN RFB 2.229/2024 |
| FAQ example `AA.345.678/0003-??`: two readings disagree (`-29` vs `-86`); the saved PDF has no text layer. Our computation gives `-86` | `cnpj` cases | Read the printed page |
