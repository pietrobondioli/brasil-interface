## Domain rules

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-76 | `cpf.getInfo` returns only confirmed regions: digits 5-8 give `states: []`. Unconfirmed values never reach an output | Return 5-8 as commonly cited; or with a `confirmed: false` field | Smallest API, and no guess reaches users. `dr-a1` lists only 0-4 and 9 |
