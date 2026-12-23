## Modes, provenance, versioning, docs

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-65 | An explicit `mode` (`permissive` default, `strict` opt-in) on four divergences: voter ID SP/MG remainder 0, VIN position-9 check, Pix phone DDD, dual-format IEs (BA, PE, RN, TO, MT, SP rural). Generators always produce the strict form (C-MODE) | Strict by default; or no modes | Where only consensus supports the strict rule, strict by default would reject valid numbers issued today. Strict stays available for systems that need it |
