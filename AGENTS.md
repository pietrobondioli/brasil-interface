# brasil-interface: agent guide

What an agent cannot learn from the code. Keep it a map: rules that grow move into lints or templates.

## Fast path

| Want | Use | Not |
|---|---|---|
| A toolchain | `nix develop .#<unit>` (`ts`, `rust`, `lean`, `python`, `java`, `php`, `csharp`, `go`, `ruby`, `dart`, `elixir`, `docs`, `tools`, `repo`) | Global installs |
| Run a unit's gates | `nix develop .#<unit> -c make ci UNIT=<unit>` | Calling the linters by hand |
| Repo-wide gates (spec, Python lint, architecture, commit lint, secrets, workflows, dependency audit, drift) | `nix develop .#repo -c make repo-check` | Calling the tools by hand |
| Before every push | `make pr-ready` | Pushing and waiting for CI |
| Git hooks (gitleaks, commit message) | `make setup-hooks` | Committing without them |
| Regenerate stubs, registries, cases, docs data | `make generate` | Editing generated files |
| See what a change touches | `make plan` | Guessing |
| Rules for a function | `spec/domains/<d>/rules.pt-br.md` (normative), `spec/conventions/conventions.md`, `spec/DECISIONS.md` | Other libraries, v1 code |

## Rules the code does not show

- `spec/` is the product contract. Never invent a rule. If the spec is silent, ambiguous or wrong, stop and write it up; do not guess in code.
- v1 is reference only, at tag `legacy-v1`. Nothing is ported.
- Generated files carry a `GENERATED` header. Change the generator, then `make generate`.
- Tests compare error **kinds**, never messages.
- Fix the code, never add a lint suppression or loosen a config. An exception needs approval from Pietro or bob (the coordinating agent) and its reason written in the config, next to it.
- Core packages have zero runtime dependencies and no network code (`make arch` checks both). Hand-written files stay at or under 500 lines.
- Commit subjects follow Conventional Commits (`feat`, `fix`, `refactor`, `test`, `docs`, `build`, `ci`, `chore`, `perf`, `style`, `revert`, `spec`).
- CI security (`docs/ci-security.md`): never add `pull_request_target` or `workflow_run`, never read a secret in a pull request workflow, start every workflow with `permissions: contents: read`, pin every action to a full SHA. Only push to `main`, scheduled and release jobs may use the self-hosted runner.

## Pull requests

- Branch: `<type>/<short-kebab-slug>`, with `<type>` one of `feat`, `fix`, `spec`, `docs`, `test`, `ci`, `refactor`, `chore`. Lowercase, no internal wave codes (`wave3a`, `phase8`).
- PR title: `<type>(<scope>): <imperative summary>`. Lowercase after the colon, 72 characters or fewer, no trailing period.
- PR description: follow `.github/pull_request_template.md`.

## Lanes

Each unit owns its directory: `packages/<lang>/` (Go: `packages/go/brasilinterface/`), `proofs/` (Lean), `docs/`, `tools/`. A change to one language does not edit another.

## Done

`CI ok` is green. It is the only required check.
