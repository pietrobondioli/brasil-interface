## Signatures and kinds

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-6 | `generate` has no `seed` (C-SIG-5) | `seed` with a shared PRNG spec so every language returns the same value | A cross-language PRNG is a spec of its own. Generators are tested by properties (`satisfies isValid`), on 100 drawn values per run. No Lean theorem covers `generate` |
