## Names

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-78 | Permanent names: Go module `github.com/brasil-interface/brasil-interface/packages/go/brasilinterface` (package `brasilinterface`) and `…/packages/go/brasilinterface-apis` (package `brasilinterfaceapis`), so the Go code sits in `packages/go/` like the other languages and the last path element stays a real name; a `clashes` table in `naming.json` gives a `Br` prefix only where a module name clashes with a standard type or a reserved word (Java `BrDate`, `BrNumber`, `BrCurrency`; C#, Ruby and Elixir `BrDate`); Go keeps `Uf` (C-NAME-2, C-NAME-7) | Module path ending in `go` (`…/packages/go` as the package); Go at `packages/brasilinterface`, outside `packages/go/`; `Br` prefix everywhere; Go `UF` | A last path element named after a keyword reads badly in every import, and import paths are permanent. Prefixing only clashing names keeps every other name mechanical |
