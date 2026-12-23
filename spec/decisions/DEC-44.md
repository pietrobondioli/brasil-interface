## Domain rules

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-44 | `cnpj.generate` draws positions 1-12 from `0-9A-Z` | Digits only | Tests should exercise the alphanumeric path. Digits-only can come later as an option |
