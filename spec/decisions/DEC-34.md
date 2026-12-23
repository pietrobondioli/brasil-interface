## Modes, provenance, versioning, docs

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-34 | Case source kinds: `official`, `secondary`, `derived`, `model`, `convention` (C-PROV-3) | `official`, `rule`, `model`, `convention` | `derived` marks values we computed; `secondary` marks values printed in a secondary source or a real published number. A computed vector is never a source |
