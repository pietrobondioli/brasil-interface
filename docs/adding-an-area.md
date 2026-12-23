# Adding an area

An area is one domain (`cpf`, `state`, `passport`...). Many branches add areas at once, so each area lives in its own files. Done means: `make generate` gives no diff, `make pre-push` passes, and `CI ok` is green.

## 1. Create these files

Use `<d>` for the camelCase id, `<snake>` for snake_case, `<Area>` for PascalCase.

| Where | Files |
|---|---|
| Spec | `spec/domains/<d>/contract.json`, `rules.pt-br.md`, `rules.en.md`; `spec/catalog/functions/<d>.json` (status `ship`, doc `written` once a contract has it) |
| Decisions | `spec/decisions/DEC-<n>.md`, one per decision (see 3); `spec/decisions/source-gaps/<d>.md` if it has gaps |
| Playground | `docs/src/lib/presets/<d>.ts` (copy `presets/cno.ts`); `docs/src/lib/runners/<d>.ts` (copy `runners/passport.ts`; list ops that take no input in `noInput`) |
| ts | `packages/ts/src/domains/<d>.ts`, `packages/ts/test/<d>.test.ts` |
| Python | `packages/python/src/brasil_interface/<snake>.py`, `tests/test_<snake>.py` |
| Ruby | `packages/ruby/lib/brasil_interface/<snake>.rb`, `sig/brasil_interface/<snake>.rbs`, `test/<snake>_test.rb` |
| Go | `packages/go/brasilinterface/<snake>/<snake>.go` and `_test.go` |
| Java | `packages/java/src/main/java/br/com/brasilinterface/<Area>.java`, `src/test/.../<Area>Test.java` |
| C# | `packages/csharp/src/BrasilInterface/<Area>.cs`, `tests/BrasilInterface.Tests/<Area>Tests.cs` |
| PHP | `packages/php/src/<Area>.php`, `tests/<Area>Test.php` |
| Dart | `packages/dart/lib/<snake>.dart`, `test/<snake>_test.dart` |
| Elixir | `packages/elixir/lib/brasil_interface/<snake>.ex`, `test/brasil_interface/<snake>_test.exs` (registry coverage for the area goes here too, not in `registry_new_test.exs`) |
| Rust | `packages/rust/core/src/<snake>.rs` and its tests |

Network clients go in each package's `apis/` instead, and the case file says `"package": "apis"`.

## 2. Add one line to each list

Add your line anywhere in the TypeScript, Ruby and Python lists; `python3 -I scripts/split_areas.py` sorts them. It does not touch the Rust list: put that line in sorted order by hand (`cargo fmt` checks it).

- `packages/ts/src/index.ts`: `export * as <d> from "./domains/<d>.js";`
- `packages/rust/core/src/lib.rs`: `pub mod <snake>;`
- `packages/ruby/lib/brasil_interface.rb`: `require_relative "brasil_interface/<snake>"`
- `packages/python/pyproject.toml`, only when a function is named `format` or `list`: `"src/brasil_interface/<snake>.py" = ["A001"]`

An area with an `isValid` also needs a row in `DOMAINS` of `packages/rust/core/src/explain.rs` if it has a check digit, or its id in `without_check_digit` of `packages/rust/cli/tests/explain.rs` if it has none.

Every other list (registries, pins, catalog, cases, site data, docs pages) is generated. Edit no file with a `GENERATED` header.

## 3. Decisions

The file name is the id, and the spec tools accept only `DEC-<number>`. Use only the numbers your task assigns you (for example DEC-300 to DEC-319). Without a block, ask the coordinator before you write one. If git reports an add/add conflict on a DEC file, move yours to the next free number in your block and update its references.

## 4. Commands

```sh
nix develop .#repo -c make generate                 # after every spec change; commit the output
nix develop .#<unit> -c make test-one UNIT=<unit> ONLY=<d>   # fast loop for one language
nix develop .#<unit> -c make cases UNIT=<unit> DOMAIN=<d>    # the shared cases through one language
make pre-push                                       # before every push
```

After merging main: take main's version of the joined files (`spec/catalog/catalog.json`, `spec/DECISIONS.md`, `docs/src/lib/runner-presets.ts`), run `python3 -I scripts/split_areas.py`, then `make generate`. `.gitattributes` merges the one-line lists by union; the split script and `make generate` remove any line it doubles.
