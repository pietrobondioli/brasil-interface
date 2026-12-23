## Signatures and kinds

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-4 | `format`/`parse` check shape only (C-SIG-2) | `format` requires a valid check digit | One function (`isValid`) answers validity. Forms often show a typed value formatted next to an "invalid" message. Round trips stay simple to state and prove |
