## Errors

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-9 | One error type per package and language, with a closed `kind` enum (5 offline, 6 network kinds) plus `function`, `message`, optional `rule` and `field`. Messages are English and not tested (C-ERR-1..4) | A class per kind; localised PT-BR messages | 11 classes × 10 languages is a lot of surface, and Go and Rust use one type with a kind anyway. Tests compare kinds, never text. The docs explain each kind in PT-BR |
