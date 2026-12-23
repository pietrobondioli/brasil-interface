## Normalisation

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-12 | Only ASCII digits; no NFKC folding (C-NORM-4) | NFKC (fullwidth `５` becomes `5`) | No Brazilian input method produces non-ASCII digits. NFKC needs Unicode tables in every runtime and the Lean model. Rejecting is simple and testable |
