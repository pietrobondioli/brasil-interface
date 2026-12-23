## Signatures and kinds

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-25 | `getFormat` returns a record `{ format: "mercosul" \| "legacy" }` | A bare string | All `inspect` ops return records, so they can grow fields without a breaking change |
