## Domain rules

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-46 | `email.isValid` follows WHATWG "valid e-mail address", ASCII only, no length limits beyond the 256 cap | RFC 5322 | There is no government rule (DEC-60). WHATWG is what browsers enforce; RFC 5322 accepts forms nobody wants in a form field |
