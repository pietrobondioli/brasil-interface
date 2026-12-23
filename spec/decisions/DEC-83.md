## Interface format and testing

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-83 | New kind `build`: `(record<T>) -> string` assembles a payload from a record. The Pix BR Code domain is `pixCode` (`isValid`, `getInfo`, `build`); the pending `pixPayload` rows are replaced. **Pietro can still flip this before merge** | Keep `pixPayload.generate` | `generate` means a random valid value everywhere else (C-SIG); a BR Code is built from the caller's key, name and city, so it needs its own kind |
