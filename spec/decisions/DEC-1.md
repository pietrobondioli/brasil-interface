## Scope and catalog

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-1 | Behaviour docs come first for the core 40 plus every op of `cpf`, `cnpj`, `pis`, `cnh`, `voterId`, `renavam`. Each catalog function says whether its doc is `written` or `pending` (C-PROV-6) | Only `cpf.*` | The six share the weighted mod-11 check-digit family; documenting them together gives one tested description of that family |
