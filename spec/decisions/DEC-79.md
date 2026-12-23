## Scope and catalog

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-79 | No separate API operation list. Each upstream (IBGE, BCB SGS, BCB PTAX, BCB Focus, BrasilAPI, and the held ones) is a domain whose calls are catalog functions of kind `network` in package `apis`, with a behaviour doc, a contract and cases like any other function. Duplicates of existing ids are dropped (`viaCep.getAddress` and `brasilApi.cep` are `cep.getAddressInfo`; `viaCep.search` is `cep.getInfoByAddress`), and so is the CLI form `brasili api` | A per-upstream file (`apis/<name>.json`) next to the catalog | One id per behaviour and one pipeline (doc, contract, cases). Every API item is pending, so nothing that ships changes. Function names stay leads until each doc is written |
