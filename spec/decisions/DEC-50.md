## Signatures and kinds

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-50 | A typed non-identifier argument that is not valid (a date that does not exist, an unknown UF) raises `invalid_argument`, not `invalid_input` | `invalid_input` | `invalid_input` is kept for the identifier being checked; the date and UF are arguments |
