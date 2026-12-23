## Interface format and testing

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-39 | Cases live in `contract.json`; `spec/cases/<d>.json` is generated (contract + oracle model cases) and committed | Hand-written case files | One place to edit; generated files are checked by `check-generated` |
