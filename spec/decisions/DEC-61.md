## Domain rules

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-61 | CPF ships with its known detection limit: a single-digit change at positions 1 and 6 can go undetected (178,512,392 of 99 billion substitutions, 0.18%) | Claim every single-digit error is caught; or hold CPF until the Receita text is read | The algorithm is universal consensus. The Lean model (`lean-cpf-model`) proves the limit, so the docs state it |
