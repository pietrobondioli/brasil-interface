## Signatures and kinds

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-26 | `generate` takes `uf` as an option (C-SIG-9); functions that need a UF take it as an argument (the date functions use the option too, DEC-72) | UF as an argument everywhere | Keeps every generator `(options?)`; the CLI and MCP `generate` tool stay uniform |
