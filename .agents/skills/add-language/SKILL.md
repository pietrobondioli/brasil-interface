---
name: add-language
description: Add a new language package to brasil-interface, from empty directory to `make ci` green on the shared conformance runner and fresh oracle vectors. Use when starting packages/<lang> or porting a domain family to a language that has none.
---

# Add a language

The exemplars are `packages/ts/` and `packages/rust/`. Read them before writing code: same layout, same order, same helpers. A new language passes the same cases and the same fuzzer as they do.

## 1. Read (in this order)

1. `spec/conventions/conventions.md` (kinds, names, errors, null and options, normalisation, modes, network) and your column of `spec/conventions/naming.json`.
2. `tools/conformance/PROTOCOL.md` (the eval protocol, `conformance.json`, `na_tags`).
3. The behaviour docs `spec/domains/<d>/rules.en.md` and the contracts `spec/domains/<d>/contract.json` of every domain that has a contract.
4. `tools/contract/interp.py` (normalisation and the weighted-sum descriptor of the document numbers) and `spec/tools/descriptor.py` (the other core domains): the exact semantics.
5. One exemplar end to end: `packages/ts/src/normalise.ts`, `digits.ts`, `domains/cpf.ts`, `eval.ts`, and its backend `tools/codegen/langs/ts.py`.

## 2. Layout

```
packages/<unit>/
  Makefile            fmt, lint, test, conformance, ci   (ci = all four, after installing deps); mutation where the language has a tool
  conformance.json    {"eval": [argv run from this dir], "na_tags": [...]}
  <manifest>          package name from naming.json; zero runtime dependencies in core
  src/...             error type, normalise, check digits, one module per domain, eval adapter
  tests/...           native unit tests (the language's usual dir: test/ in Ruby, Elixir, Dart): a few idiomatic tests per domain, plus one in-process conformance test (below)
  apis/               the second package: network clients, its own manifest, conformance.json ("package": "apis"), src and tests
tools/codegen/langs/<unit>.py   render(domains) -> {path: text}: eval dispatch, signature pins, contract data tables
tools/codegen/test_lang_<unit>.py   its tests: the tools unit gates ruff ALL, pyright strict and 100% line and branch coverage
```

The `apis` package holds the network functions (C-NET-4). It imports nothing from core, and the same Makefile runs the gates of both.

The directory is `packages/<unit>`, except where the package id is a path: Go lives in `packages/go/brasilinterface` and `packages/go/brasilinterface-apis` (its module paths) and is mapped to unit `go` in `scripts/ci_plan.py` and the root `Makefile`.

`python3 -E -s -m tools.codegen.main` (from the repo root) runs every backend, so it also rewrites other units' generated files. Commit only your own; when several people edit units at once, run it on a scratch copy of `spec/` and `tools/`.

`conformance` target: build the eval program, then from the repo root
`python3 -E -s -m tools.conformance.run packages/<unit>`, the same for `packages/<unit>/apis`, and `python3 -E -s -m tools.conformance.fuzz packages/<unit> --n 10000`.
CI then runs `make differential UNIT=<unit>`: the same fuzz against the Lean oracle on every modelled domain, CNH included.

**Coverage.** `test` fails below 100% lines and branches on the library, generated code included. Count conformance in process: the eval handler lives in the library (the eval program is only the stdin/stdout loop), and one test loads every case from `spec/cases/` and `tools/replay/cases/` (walk up to find them), skips `property` cases and `na_tags`, and judges like `run.py` `check()`. Exemplars: `packages/ts/test/conformance.test.ts`, `packages/rust/conformance/tests/cases.rs`. The network cases run against `tools/replay/server.py`, started as a script; no test calls a live service. Delete dead defensive code and unreachable retries instead of testing them; inject the random source to test reachable retries.

**Mutation.** Where the language has a tool (Stryker, cargo-mutants, mutmut, PIT, Infection, Stryker.NET, gremlins), a `mutation` target writes `mutation.json` `{"killed", "total"}` and exits 0 when mutants only survive. Add the unit's score to `.github/mutation-baseline.json`; the nightly ratchet opens an issue on a drop.

## 3. Build in this order

1. **Error type** (C-ERR-3/4): one type, `kind` enum (invalid_input, invalid_check_digit, invalid_argument, unsupported, out_of_range), `function` (spec id), message. Use the name in naming.json.
2. **Normalise** (C-NORM): length cap 256 **code points** first; trim the exact White_Space set (U+0009-000D, U+0020, U+0085, U+00A0, U+1680, U+2000-200A, U+2028, U+2029, U+202F, U+205F, U+3000); drop the domain separators anywhere; upper-case ASCII a-z only (CNPJ); check length and ASCII alphabet. Return the canonical form or fail.
3. **Check digits**: one weighted-sum helper (`sum(value(c) * w)`, value = code - 48 so CNPJ letters work), then each domain's map from its doc table. CNH is the custom `dsc` rule (cnh.R4, R5). voterId: remainder map with the SP/MG mode rule; DV2 uses DV1 as written.
4. **Domains**: the document numbers first (cpf, cnpj, pis, renavam, voterId, cnh), then ie, municipality, currency, date, boleto, pixCode. Exactly the functions in the codegen model (catalog `ship` + `doc: written`), 37 in core and 6 in `apis`; nothing more (no public symbol without a spec id).
5. **Options**: in the language's style from naming.json `options` and `optionsType` (kwargs, named params, Java builder, C# overload + `{Op}Options` record with `init` properties, Go functional options `With{Option}`). Mode is `permissive` (default) or `strict`. Error kind members follow naming.json `errorKind`.
6. **Eval adapter + codegen backend**: generated dispatch from `tools/codegen/model.py`; only the library error type becomes `{"error": {...}}`; anything else is `{"crash": ...}`. The backend also emits every contract `data` table (key -> `{rule, values}`) as a constant; `getInfo` reads that constant, never a retyped table (a function with a `lookup` entry needs no hand-written logic at all). Generated code must already pass the language formatter. Run `python3 -E -s -m tools.codegen.main`.
7. **`apis`**: error type with the C-ERR-2 kinds, one client options type (C-NET-5), one GET with the C-NET-3 retries, then bcbSgs and ibge.
8. **Native tests, Makefile, conformance.json.** Then `nix develop .#<unit> -c make ci UNIT=<unit>` from the repo root until green.

## 4. Traps (each one was hit or nearly hit)

| Trap | Languages | Do instead |
|---|---|---|
| Platform trim strips the wrong set | all: JS `trim` (U+FEFF), Java `strip` (misses U+00A0), Python `strip` (U+001C-001F), PHP/Ruby `trim`/`strip` (NUL), Dart `trim` (U+FEFF), C# `Trim` | Explicit character set |
| Trim by a regex such as `[ws]+$` takes quadratic time on a long run of spaces inside the value (100,000 spaces: 56 s in Elixir) | Backtracking engines: TS, Java, Elixir, PHP, Python | Loop over characters, or put `(?<![ws])` before the trailing run. Test with 200,000 spaces |
| Length in UTF-16 units or bytes | Java, C#, Dart, JS (UTF-16); Go, Rust, PHP `strlen` (bytes); Elixir `String.length` (graphemes) | Count code points: `codePointCount`, `EnumerateRunes`, `runes.length`, `utf8.RuneCountInString`, `mb_strlen`, `String.to_charlist |> length` |
| "Digit" tests accept Unicode digits | Python `str.isdigit` and `re` `\d`, C# `char.IsDigit` and Regex `\d`, Java `Character.isDigit`, Elixir `\d` with `u` | Compare with `'0'..'9'` or `[0-9]` |
| Upper-case folds non-ASCII (`ç` to `Ç`, `ß` to `SS`, Turkish `i`) | Python `upper`, Ruby `upcase`, Java `toUpperCase()`, C# `ToUpper`, Elixir `String.upcase`, Dart `toUpperCase` | Map `a`-`z` only |
| Catching every exception in the adapter hides C-ERR-6 bugs | all | Catch only the library error type |
| A typed enum cannot carry `mode: "loose"` | Java, C#, Go, Rust, Dart | Put `bad-option-value` in `na_tags`; dynamic languages run it. PHP can run it by taking `Mode\|string` |
| Unknown option names (`unknown-option` cases) dropped without an error | all; the library of a typed or named-argument language cannot receive one, so only the adapter sees it | Generate the declared option keys per function. The adapter checks `options` against them before the call, also on functions with no options, and checks record keys too: `invalid_argument` with `field` = the key (C-OPT-1). Do not put the tag in `na_tags` |
| Numbers as identifiers | static languages cannot pass them | `dynamic-only` in `na_tags`; dynamic languages return false / invalid_input |
| Generator never draws one end of a range | all | voterId UF is 01-28 inclusive (28 = Exterior) |
| Property cases (`generateIsValid`, `formatParseRoundTrip`) | all | Nothing to do: the shared runner composes them from your eval program |
| `String#delete(a, b)` keeps only chars in all sets (a no-op for separators) | Ruby | One string with every separator |
| A module named `Data` shadows `::Data`, breaking `Data.define` | Ruby | Name it `Tables` |
| `IO.binstream` fails on UTF-8 stdin (`no_translation`) | Elixir | `IO.stream(:stdio, :line)` and `IO.write` |
| No Hex in the Nix shell | Elixir | `install`: `mix local.hex --force --if-missing` and `mix local.rebar --force --if-missing` |
| Helpers exported by accident | Go | Put them in `internal/`; lint with `.golangci.yml`; `gofumpt -l` exits 0 even with output, so test its output is empty |
| SDK not found or nullable warnings off | C# | Use the shell's `DOTNET_ROOT`; `<Nullable>enable</Nullable>` and warnings as errors |
| Locale-dependent case and formatting | Java | `Locale.ROOT`; Error Prone needs the `--add-exports` lines in `.mvn/jvm.config`; NullAway in tests too |
| The HTTP library follows redirects | most; not Ruby `net/http` or Java `HttpClient` | Turn it off (C-NET-6); case `ibge.listStates.0005` fails if a client follows one |
| The timeout covers one socket read, not the whole reply | Python `urllib`, Ruby `net/http`, Java `HttpClient` (headers only) | A deadline over the request and its body |
| A line break in `userAgent` starts another header, and a port above 65535 is read as no port | PHP, C# (header); Rust (port) | Check both options first (C-NET-2); cases `ibge.listStates.x027` to `x038` |
| The HTTP library sends a GET again by itself | C# `SocketsHttpHandler`, Java `HttpClient` | Turn it off; where there is no switch (Java), tag `library-resend` in `na_tags` (C-NET-3) |
| A hand-written JSON reader overflows the stack on a deeply nested reply | Java | A depth limit; a deeper reply is `upstream` |
| The platform's HTTP date parser refuses two of the three forms, takes others, picks its own century, reads the locale or rolls 31 February over | all but Go refuse or misread one; Go's pivot year is 69 | One regular expression per form, a fixed list of month names, and a real-date check (C-NET-3) |
| A bare `?` or `#` at the end of `baseUrl` leaves an empty query, or none, in the parsed URL | Go, Java, C#, Ruby, PHP | Check the text, not the parsed parts (C-NET-2) |
| `invalid_argument` without its `field` | all | One helper that raises it, with `field` as a required parameter; the shared runner fails an error without it (C-ERR-4) |
| A regex with the Unicode flag gives null on text that is not UTF-8 | PHP | Check `preg_match('//u', $text)` first, on every path |
| A nil functional option panics | Go | One helper applies the options and skips nil (C-OPT-2) |
| `Optional` is not serializable, so an exception field of that type is null after a round trip | Java | Keep a plain value and wrap it in the getter |
| The mutation tool counts coverage per package and reports `NOT COVERED` | Go (gremlins) | `--coverpkg ./...` |
| `$` in a regex matches before a final newline | Python, PHP, Ruby, Elixir, C# | `\Z`, `\z` or the `D` flag |
| Native gems link the host libm | Ruby, any native build | The flake shells unset `NIX_CFLAGS_LINK` and `LD_LIBRARY_PATH`; never add host `-L` paths |

## 5. Done

- `nix develop .#<unit> -c make ci UNIT=<unit>` is green: fmt, lint at the strictest preset the language has (a rule may be off only in config, with a one-line reason, when it contradicts the spec or the language's idiom; never inline), 100% coverage, 0 failing cases, 0 fuzz differences.
- `make differential UNIT=<unit>` gives 0 differences against the Lean oracle; the tools unit stays at 100%.
- Files under 500 lines, functions under 60 lines.
- Report every place the spec was silent, ambiguous or unidiomatic for the language, with the spec change you propose. Add new traps to the table above.
