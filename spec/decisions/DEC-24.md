## Signatures and kinds

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-24 | `inspect` (`getInfo`, `getFormat`, `getState`) raises on invalid input; a local `lookup` never raises for its key: malformed or absent, it gives none (C-SIG-6, C-NULL-1). A `network` function raises for a malformed key | `getInfo` returns null for invalid input; or a lookup raises for a malformed key | For `inspect`, null would hide why the value was refused. A lookup answers one question, whether the table has a row for this key, and one rule covers every lookup. A network function raises because that avoids a request |
