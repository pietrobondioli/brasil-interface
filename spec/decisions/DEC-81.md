## Interface format and testing

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-81 | Contracts can carry data: a row table (`data.<name>` with `rule`, `columns`, `rows`), or a reference to a table file in `spec/data/<name>.json` (id, `dataVersion`, sources, licence, columns, rows). A `lookup` function names its table and match columns in `tableLookup`; each match says how the input is folded (`null`, a C-NORM id, or a domain rule id). A mask can be keyed by canonical length, and a `select` descriptor applies no rule to a value with no entry (contract-format §3, §4) | Data as prose in the docs; a separate lookup DSL | Holidays, municipalities and IE forms are data, and a row change should not be a code change. Ten languages load the same JSON |
