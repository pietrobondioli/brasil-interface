## Scope and catalog

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-69 | The catalog lists the whole v1.0 scope, and each item says whether its behaviour doc is `written`, `uncontracted` (specified, no contract yet) or `pending`. Pending items claim no signature, output shape or provenance (`unverified`). Only written functions may be implemented (C-PROV-6) | Drop everything without a doc from the catalog; or mark it `hold` | Scope stays visible in one place, and a code generator or agent can tell from one field what is safe to build. `hold` means "decided not to ship yet", which is a different fact |
