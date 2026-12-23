## Interface format and testing

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-94 | In Go, Rust and Elixir the return shape follows from the contract: can the function fail, and can it find nothing (C-ERR-5). A lookup that takes a UF has an error return; `generate` with only bool or enum options has none | Decide by kind ("lookups never fail"); or an error return wherever `errors` is not empty | `municipality.getCodeByName` both fails and finds nothing, which `(T, bool)` cannot say. An error no typed caller can cause is noise on every `generate` call |
