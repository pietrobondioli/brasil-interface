## Interface format and testing

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-92 | Every data table ships inside `core`. A large one (municipalities) is a generated module that only the domains reading it load. A new data release is a minor of `core` (C-VER-3) | A separate `data` package per language | `core` has zero runtime dependencies, so it could not read a table from another package, and `municipality` belongs in `core` |
