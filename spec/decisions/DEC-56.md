## Domain rules

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-56 | `rg.isValid` checks SP, RJ and MG check digits as `consensus`; other UFs are format only, and asking for a check digit there raises `unsupported` for that UF whatever the value (DEC-70) | Format only everywhere; or extend one algorithm to all UFs | Only those three UFs have a known rule. The CIN uses the CPF as its number (Decreto 10.977/2022) |
