## Signatures and kinds

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-23 | Predicates never raise for the value, but do raise `invalid_argument` for a bad option or UF (C-SIG-1, C-ERR-1) | Return `false` for everything | `ie.isValid(v, "XX")` is a programming error. Returning `false` hides the bug and looks like an invalid IE |
