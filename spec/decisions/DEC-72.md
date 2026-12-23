## Signatures and kinds

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-72 | The date functions take `uf` as an option (national scope when absent), like `generate` (DEC-26). No function has an optional positional argument, and `list` has no generic `filter` parameter (`listBy*` covers it) | A required positional `uf` with a national code; or the optional positional with per-language overloads | The kind table holds with no exceptions, and every language writes the call the same way |
