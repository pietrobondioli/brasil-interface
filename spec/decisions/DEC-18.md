## Modes, provenance, versioning, docs

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-18 | `phone.isValid` always checks the 67 DDDs (no `mode`); only Pix phone keys get the strict/permissive split (DEC-65) | A `mode` on phone too | A phone validator that accepts DDD 10 would surprise users. Pix keys are the one place a payment system defines its own syntax |
