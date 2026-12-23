## Interface format and testing

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-74 | Validity dates (`validFrom`, `validUntil`) live on data rows whose truth changes with a law (holidays, DDDs), plus an `asOf` option where a function has no date argument; without `asOf`, every row ever in force counts. CNPJ letters are valid on any date (C-SIG-11) | Dates on every rule; or no dates at all | The tables are where dates actually matter. CNPJ letters only widen the format, so no clock is needed |
