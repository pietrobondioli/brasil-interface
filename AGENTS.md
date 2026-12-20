# brasil-interface: agent guide

What an agent cannot learn from the code. Keep it a map: rules that grow move into lints or templates.

## Fast path

| Want | Use | Not |
|---|---|---|
| A toolchain | `nix develop .#<unit>` (`ts`, `rust`, `lean`, `python`, `java`, `php`, `csharp`, `go`, `ruby`, `dart`, `elixir`, `docs`) | Global installs |
| Run a unit's gates | `nix develop .#<unit> -c make ci UNIT=<unit>` | Calling the linters by hand |
| Before every push | `make pr-ready` | Pushing and waiting for CI |
| Regenerate stubs, registries, cases, docs data | `make generate` | Editing generated files |
| See what a change touches | `make plan` | Guessing |
| Rules for a function | `spec/domains/<d>/rules.pt-br.md` (normative), `spec/conventions/conventions.md`, `spec/DECISIONS.md` | Other libraries, v1 code |

## Rules the code does not show

- `spec/` is the product contract. Never invent a rule. If the spec is silent, ambiguous or wrong, stop and write it up; do not guess in code.
- v1 is reference only, at tag `legacy-v1`. Nothing is ported.
- Generated files carry a `GENERATED` header. Change the generator, then `make generate`.
- Tests compare error **kinds**, never messages.
- Fix the code, never add a lint suppression or loosen a config.
- Core packages have zero runtime dependencies.

## Lanes

Each unit owns its directory: `packages/<lang>/`, `verify/` (Lean), `docs/`, `tools/`. A change to one language does not edit another.

## Done

`CI ok` is green. It is the only required check.
