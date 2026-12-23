## Scope and catalog

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-3 | `cep.getAddressInfo`, `cep.getInfoByAddress` live in `apis` (`package: "apis"` in the catalog) | Keep them in `core` as brazilian-utils does | `core` is offline with zero runtime dependencies. Keeping the ids keeps a one-to-one map with brazilian-utils |
