## Normalisation

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-32 | `+` is never a separator; a domain that accepts `+55` states it as a rule (C-NORM-3, `phone.R9`) | `+` as a phone separator | With `+` as a separator, `+1 (2)99999-9999` reads as DDD 12 + a valid mobile |
