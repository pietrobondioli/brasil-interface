# Cross-cutting conventions

Every rule here has an id (`C-…`) so specs, behaviour docs, codegen and review findings can point at it. Contract choices and their rejected alternatives are in [`../DECISIONS.md`](../DECISIONS.md) and are linked as `DEC-n`.

These conventions bind every function in [`../catalog/catalog.json`](../catalog/catalog.json), in all 10 languages, the CLI and the MCP server. The per-language names are machine-readable in [`naming.json`](naming.json).

---

## 1. Function kinds and canonical signatures

Every catalog function has exactly one `kind`. The kind fixes the shape of the signature, the error behaviour and the case kinds the conformance harness runs. A domain cannot invent a new shape; it needs a new kind here first.

| Kind | Ops (catalog) | Canonical signature | On bad input |
|---|---|---|---|
| `predicate` | `isValid`, `isValidLandline`, `isValidMobile`, `isValidService`, `isHoliday`, `isBusinessDay` | `(value, options?) -> bool` | Returns `false` for any bad **value** and never raises because of it. Raises only for a bad option or non-value argument (C-SIG-1) |
| `format` | `format` | `(value: string, options?) -> string` | Raises `invalid_input` |
| `parse` | `parse` | `(value: string, options?) -> string` (canonical form) | Raises `invalid_input` |
| `generate` | `generate` | `(options?) -> string` (canonical form unless `formatted: true`) | Raises `invalid_argument` for bad options |
| `inspect` | `getInfo`, `getFormat`, `getState` | `(value: string, options?) -> Record` | Raises `invalid_input` (shape) or `invalid_check_digit` |
| `lookup` | `get`, `getBy*`, `getCodeByName`, `getNameByCode`, `getCapital`, `getTimezone`, `getDescription` | `(key) -> optional<T>`, where `T` is a record or a string | Never raises for the key: any key not in the table, malformed or not, gives **none** (C-NULL-1). This is for local tables; a `network` function raises for a malformed key. A bad non-key argument (UF) raises `invalid_argument` |
| `list` | `list`, `listBy*`, `getRegions`, `getHolidays` | `(options?) -> list<T>`; `listBy*` take their key as the first argument | Bad option or key -> `invalid_argument`. Empty result -> empty list. Order: C-NULL-2. No generic `filter` parameter: `listBy*` covers filtering (DEC-72) |
| `convert` | `convertTo*`, `removeInternationalDialingCode`, `removeAccents`, `capitalize` | `(value, options?) -> value` | Raises `invalid_input` |
| `calendar` | `addBusinessDays`, `subBusinessDays`, `differenceInBusinessDays` | `(date, n \| date, options?) -> date \| int` (dates are ISO strings, C-SIG-10) | Raises `invalid_input` for a bad date, `invalid_argument` / `unsupported` for options |
| `build` | `build` | `(record<T>) -> string`: assembles a payload from a record (`pixCode.build`) | Raises `invalid_argument` for a bad or unknown field (C-ERR-3 `field` names it; C-OPT-1) |
| `network` | Functions of upstream domains (`ibge.getMunicipality`, `bcbSgs.getSeries`, …), `cep.getAddressInfo`, `cep.getInfoByAddress` | `(args..., options?) -> Record \| none` for single results, `Record[]` (possibly empty, C-NULL-2) for searches; async where the platform is async (C-NET-1) | Raises `invalid_argument` or `invalid_input` before any request, or a network error kind (C-ERR-2) |

Rules:

- **C-SIG-1. Predicates never raise because of the value.** Any string (empty, garbage, too long, a date that does not exist) gives `false`. A value that is not a string (C-NORM-1) gives `false`. A predicate raises only for an option or a non-value argument (a UF), and that check never looks at the value: `invalid_argument` for a bad one, `unsupported` for one whose rules are on hold (named by a `DEC-n`). So a hold covers a whole option or argument value (a UF, `mode: strict` for a UF), never part of the value space. Where a hold touches only some values, the predicate holds the whole option value, or a separate `inspect` function reports a status. `mode` exists only on predicates (C-MODE-1). Go and Rust: a predicate returns plain `bool` when it cannot raise (no options, or only closed enums, which their types cannot misspell: `naming.json` `enum`); it returns `(bool, error)` / `Result<bool, Error>` when it takes a free-form string argument or option such as a UF. Elixir `valid?` returns a boolean and raises `BrasilInterface.Error` for a bad option or argument (no `!` twin). DEC-70.
- **C-SIG-2.** `format` and `parse` check **shape only** (length, alphabet, fixed prefixes after normalisation). They do not check check digits. `isValid` is the only function that answers "is this a real-looking number". Reason and the rejected alternative: DEC-4.
- **C-SIG-3.** `format(x)` returns the domain's display mask. `parse(x)` returns the canonical form (C-NORM-6). For every `x` where `parse(x)` succeeds: `parse(format(parse(x))) == parse(x)` and `isValid(x) == isValid(parse(x)) == isValid(format(parse(x)))`. These are conformance round-trip cases and Lean theorems.
- **C-SIG-4.** No partial (as-you-type) formatting. A value with the wrong length is `invalid_input` for `format`. DEC-5.
- **C-SIG-5.** `generate` returns a value that is valid in **every** mode (C-MODE-3) and, for documents, is marked "test data only" in docs, CLI help and the MCP tool description. No `seed` parameter in v1.0. DEC-6. Generators need not be cryptographically secure: any uniform source seeded from the platform (OS entropy or the clock) is enough for test data, so a zero-dependency core needs no CSPRNG.
- **C-SIG-6.** `inspect` functions require a valid value (as `isValid` with default options). They never return partial info for an invalid value. Normalisation, `rejectAllSame` and `constraints` failures are shape errors (`invalid_input`); only a failed check-digit descriptor gives `invalid_check_digit`.
- **C-SIG-7.** A function has at most one options parameter. All options are optional and have a default stated in the contract. No positional booleans. A function with no options has no options parameter (`cnpj.format(value)`, not `cnpj.format(value, options?)`), so no language gets an empty options type.
- **C-SIG-8.** Functions are pure and stateless, apart from `generate` (randomness) and `network`. No module-level state, no caches that change results, no dependence on call order (v1's `decideStrategy` broke this).
- **C-SIG-9.** A function whose result is meaningless without a UF takes it as a required argument (`ie.isValid(value, uf)`). A function where the UF only narrows or widens the answer takes it as the option `uf`: `generate` (a random supported UF when absent, DEC-26) and the date functions (national scope when absent, DEC-72). No function has an optional positional argument.
- **C-SIG-10. Dates are ISO strings.** A date parameter or result is a calendar date string `YYYY-MM-DD` (four-digit year, two-digit month and day, zero-padded) in every language, the CLI and MCP. No time and no time zone. The library checks it: a string that does not name a real Gregorian day from `0001-01-01` to `9999-12-31` (`2026-02-30`, `2026-2-3`) is a bad value, so a predicate returns `false` and any other function raises `invalid_input`. Native date overloads may be added later as a minor change. DEC-71.
- **C-SIG-11. Validity dates live on data rows.** Rows of a data table whose truth changes with a law (holidays, DDDs) carry `validFrom` and `validUntil` (ISO dates, both inclusive, either may be absent for an open end). A function that reads such rows answers for its own date argument (date functions), or takes an `asOf` option (ISO date) when it has none (DDD checks). Without `asOf`, a row counts if it was ever in force. Rules do not carry dates: a rule that changes with a law gets a new rule id or becomes a data row. Identifier formats that only widen (CNPJ letters) are valid on any date. DEC-74.
- **C-SIG-12. Check order.** Every function checks its options first, then its arguments other than the value (in signature order), then the value. The first failure decides the error: `ie.isValid(null, "XX")` raises `invalid_argument`, and `date.getHolidays(0, { uf: "ES" })` raises `unsupported`. A rule that needs more than one of them (`startDate` after `endDate`, a due date out of range) is checked after all of them. DEC-70.

## 2. Names (10 languages)

The machine-readable map is [`naming.json`](naming.json). Codegen, docs, CLI and MCP read only that file. The rules:

- **C-NAME-1.** Spec ids are `domain.op` in lowerCamelCase, from brazilian-utils where the function exists there. New ids follow the same pattern (`rg.isValid`, `ie.format`).
- **C-NAME-2.** Words split on lowerCamel boundaries. Acronyms are words: `nfeKey` -> `NfeKey`, `cnpj` -> `Cnpj`, `cid10` -> `Cid10`. We never upper-case acronyms (`CNPJ`), in any language, so the name is mechanical. DEC-7.
- **C-NAME-3.** A predicate `isX` becomes `x?` in Ruby and Elixir (`isValid` -> `valid?`, `isHoliday` -> `holiday?`, `isValidMobile` -> `valid_mobile?`). Every other language keeps the `is` prefix in its own case.

| Language | Module of domain `licensePlate` | `cpf.isValid` | `licensePlate.convertToMercosul` | Options |
|---|---|---|---|---|
| TS/JS | `@brasil-interface/core/license-plate`, namespace `licensePlate` | `cpf.isValid(v)` | `licensePlate.convertToMercosul(v)` | object literal, typed interface |
| Python | `brasil_interface.license_plate` | `cpf.is_valid(v)` | `license_plate.convert_to_mercosul(v)` | keyword-only args |
| Java | `br.com.brasilinterface.LicensePlate` (final class, static methods; Maven groupId `br.com.brasil-interface`, DEC-80) | `Cpf.isValid(v)` | `LicensePlate.convertToMercosul(v)` | overload without options + a `{Op}Options` final class with a builder (one per function, `naming.json` `optionsType`; records have no builders) |
| PHP | `BrasilInterface\LicensePlate` (final class, static methods) | `Cpf::isValid($v)` | `LicensePlate::convertToMercosul($v)` | named args |
| C# | `BrasilInterface.LicensePlate` (static class) | `Cpf.IsValid(v)` | `LicensePlate.ConvertToMercosul(v)` | overload without options + a `{Op}Options` record with `init` properties (no optional positional params, so `Cpf.Format(v, true)` does not compile) |
| Go | package `licenseplate` under module `…/packages/go/brasilinterface` (package `brasilinterface`; apis `…/packages/go/brasilinterface-apis`, package `brasilinterfaceapis`) (DEC-78) | `cpf.IsValid(v)` | `licenseplate.ConvertToMercosul(v)` | variadic functional options `cpf.WithMode(...)` (DEC-8) |
| Rust | `brasil_interface::license_plate` | `cpf::is_valid(v)` | `license_plate::convert_to_mercosul(v)` | `Options` struct + `Default`, `_with(v, opts)` variant |
| Ruby | `BrasilInterface::LicensePlate` (module functions) | `Cpf.valid?(v)` | `LicensePlate.convert_to_mercosul(v)` | kwargs |
| Dart | `package:brasil_interface/license_plate.dart` (top-level functions, import with a snake_case prefix, as the `library_prefixes` lint requires) | `cpf.isValid(v)` | `license_plate.convertToMercosul(v)` | named params |
| Elixir | `BrasilInterface.LicensePlate` | `Cpf.valid?(v)` | `LicensePlate.convert_to_mercosul(v)` | keyword list |

- **C-NAME-4.** Option names follow the same case rules (`formatted`, `mode`; Python `mode=`, Go `WithMode`, C# `mode:`). Enum values: TS/Python/Ruby/Elixir use lowercase string/symbol/atom (`"strict"`, `:strict`); Java/C#/PHP/Dart/Rust/Go use a typed enum (`Mode.STRICT`, `Mode.Strict`, `Mode::Strict`, `Mode.strict`, `cpf.ModeStrict`). Go enum values are variables of a struct type with an unexported field, so no other value can be built, and the zero value means the default (DEC-70).
- **C-NAME-5.** Record fields follow the language's field case (`ibgeCode` / `ibge_code` / `IbgeCode`). A field name that is a keyword in Rust is a raw identifier (`BoletoInfo.type` is `r#type`). JSON output (CLI `--json`, MCP) always uses the spec's lowerCamel names.
- **C-NAME-6.** CLI: `brasili <domain-kebab> <op-kebab>` for every function, network ones included (`brasili license-plate convert-to-mercosul ABC1234`). MCP: one tool per kind group, derived from the function's kind: predicate → `validate`; `format`; `parse`; `generate`; `inspect`; lookup, list and calendar → `lookup`; `convert`; `build`; network → `api_call`. Each tool takes `{ "domain": <spec domain id>, "op": <spec op id>, "args": [...], "options": {...} }` (`domain` = `licensePlate`, `op` = `isValid`). `api_call` does not take the option `baseUrl` (C-NET-2). CLI options are long kebab flags (`--obfuscate`, `--formatted`, `--mode strict`); a bool flag takes no value. A record argument is one JSON object with the spec's field names (`brasili pix-code build '{"pixKey": "…", "merchantName": "…", "merchantCity": "…"}'`). `--json` prints `{"returns": …}` or `{"error": {"kind", "function", "message"}}` with C-NAME-5 keys, and an MCP tool returns the same object. Exit code 0 for any result (a predicate's `false` included), 1 for an error result, 2 for a usage error. A value of `-` reads one value per line from stdin and prints one result per line, in order.
- **C-NAME-7. Clashes.** Names are mechanical, with one exception: a domain whose module name clashes with a standard type or a reserved word of a language gets a `Br` prefix in that language only (`naming.json` `clashes`: Java `BrDate`, `BrNumber`, `BrCurrency`; C#, Ruby and Elixir `BrDate`). In C#, `Date` is a reserved word of Visual Basic, which calls the same assembly, and .NET analyzer CA1716 rejects it. A record type must not have the class name of a domain, or the name of another record, in the same package: Java nests records in the domain class, and C# and PHP keep both in one namespace, so neither would compile. A record that describes the domain itself is `<Domain>Info` (`MunicipalityInfo`, `CpfInfo`). Acronyms keep C-NAME-2 case in every language (Go `Uf`, not `UF`). DEC-78.
- **C-NAME-8. Coordinates.** The project domain is `brasil-interface.com.br` (`naming.json` `project`). Reverse-domain ids use it: Maven groupId `br.com.brasil-interface`, Java package `br.com.brasilinterface` (a package cannot hold a hyphen). pub.dev packages publish under the verified publisher `brasil-interface.com.br`. C#, PHP, Ruby, Elixir, Python, Rust and npm ids are not reverse-domain and do not change. Go keeps the repository module path. DEC-80.

## 3. Errors

- **C-ERR-1. Offline error kinds (closed set):**

| Kind | Meaning | Example |
|---|---|---|
| `invalid_input` | The value being processed has the wrong type, is empty, or has the wrong shape after normalisation (a date that does not exist included) | `cpf.format("123")`, `date.addBusinessDays("2026-02-30", 1)` |
| `invalid_check_digit` | Shape is right, check digit is wrong. Only raised by functions that need a valid value (`inspect`) | `cpf.getInfo("52998224726")` |
| `invalid_argument` | A parameter other than the value (UF, option, count) is wrong. This is a programming error | `ie.isValid("…", "XX")`, `mode: "loose"` |
| `unsupported` | Input is well-formed but the library has no rule or data for it on purpose (a hold, named by a `DEC-n`). Predicates raise it only for an option or argument value (C-SIG-1) | `date.isHoliday(d, { uf: "ES" })` while ES has held rows (DEC-57); `rg.isValid(v, "BA", { checkDigit: true })` (DEC-56) |
| `out_of_range` | A numeric or date value is outside the range the spec supports | `number.convertToWords(10**18)` |

  Display names for docs, CLI and MCP (PT-BR / EN): `invalid_input` entrada inválida / invalid input; `invalid_check_digit` dígito verificador inválido / invalid check digit; `invalid_argument` argumento inválido / invalid argument; `unsupported` não suportado / unsupported; `out_of_range` fora do intervalo / out of range; `network` erro de rede / network error; `timeout` tempo esgotado / timeout; `not_found` não encontrado / not found; `rate_limited` limite de requisições / rate limited; `auth` autenticação / authentication; `upstream` erro do serviço externo / upstream error.

- **C-ERR-2. Network error kinds (apis only):** `network` (DNS, TLS, connection), `timeout`, `not_found` (HTTP 404 on a resource lookup, only when the op does not map 404 to none), `rate_limited` (429, carries `retryAfter` when given), `auth` (missing or rejected key), `upstream` (5xx, any 3xx (C-NET-6), any other status with no kind of its own, or a body that does not match the schema). A network op that finds nothing returns **none**, not `not_found`, when the API signals "no result" distinctly (e.g. ViaCEP `{"erro": true}`); the contract of each op says which. A network op also raises the offline `invalid_argument` for a bad argument (unknown UF, malformed code) and `invalid_input` for a date that does not exist (C-SIG-10), checked before any request, so a typo never looks like "not found".
- **C-ERR-3.** Every error carries: `kind` (from the sets above, stable, tested), `function` (spec id), `message` (English, free text, not tested), and optionally `rule` (the rule id that failed, e.g. `cpf.R2`) and `field` (the argument name for `invalid_argument`). DEC-9.
- **C-ERR-4. One error type per package per language**, with `kind` as an enum field. Language mapping:

| Language | Error type | `kind` |
|---|---|---|
| TS | `class BrasilInterfaceError extends Error` | `err.kind: ErrorKind` (string union) |
| Python | `class BrasilInterfaceError(ValueError)` | `err.kind: ErrorKind` (`enum.StrEnum`) |
| Java | `final class BrasilInterfaceException extends RuntimeException` | `getKind(): ErrorKind` (enum) |
| PHP | `final class BrasilInterfaceException extends \UnexpectedValueException` | `->kind: ErrorKind` (backed enum) |
| C# | `sealed class BrasilInterfaceException : Exception` | `.Kind: ErrorKind` (enum) |
| Go | `*brasilinterface.Error` returned as `error`; sentinels `ErrInvalidInput`, … usable with `errors.Is` | `.Kind` |
| Rust | `struct Error { kind: ErrorKind, function, message, rule, field }` implementing `std::error::Error`; `#[non_exhaustive] enum ErrorKind` | `.kind` |
| Ruby | `class BrasilInterface::Error < ArgumentError` | `#kind` (symbol) |
| Dart | `class BrasilInterfaceException implements Exception` | `.kind` (enum) |
| Elixir | `{:error, %BrasilInterface.Error{kind: atom}}` from plain functions, raised by the `!` variant | `.kind` |

  `apis` packages use a sibling type (`BrasilInterfaceApiError`, …) with the same shape as the core type (Rust: `struct ApiError { kind: ApiErrorKind, … }`), whose kinds are the C-ERR-2 kinds plus `invalid_argument` and `invalid_input`, so catching offline errors never swallows network errors.
- **C-ERR-5. Go, Rust and Elixir return values.** Predicates return `bool`, with the exceptions in C-SIG-1. For every other function the contract answers two questions.
  1. **Can it fail?** Yes when `errors` has a kind other than `invalid_argument`. Also yes when it has only `invalid_argument` and a parameter or option has a type that can hold a bad value: any type except `bool` and `enum<…>`. Otherwise no.
  2. **Can it find nothing?** Yes when `returns` is `optional<T>`.

| Can fail | Can find nothing | Go | Rust | Elixir | Example |
|---|---|---|---|---|---|
| no | no | `T` | `T` | `v` | `cpf.generate` |
| no | yes | `(T, bool)` | `Option<T>` | `v \| nil` | `municipality.getByCode` |
| yes | no | `(T, error)` | `Result<T, Error>` | `{:ok, v} \| {:error, e}` | `cpf.format` |
| yes | yes | `(*T, error)`, nil pointer for none | `Result<Option<T>, Error>` | `{:ok, v \| nil} \| {:error, e}` | `municipality.getCodeByName`, `ibge.getMunicipality` |

  Why `cpf.generate` and `municipality.getCodeByName` differ although both list `invalid_argument`: `generate` lists it only for an unknown option key or a value of the wrong type, and the Go and Rust compilers refuse both. `getCodeByName` lists it for the UF, which is a string, so any caller can pass `"XX"`. In Elixir a function that can fail also has a raising `name!/n` twin; one that cannot has no twin, and raises `BrasilInterface.Error` for a bad option, as a predicate does. DEC-94.
- **C-ERR-6.** No other exception type may escape a public function (no `IndexError`, `NullPointerException`, panic). The conformance harness asserts the type, not only "it threw". A panic in Rust or Go is a failed case.

## 4. "No result" and options per language

- **C-NULL-1.** "No result" (**none**) is only for `lookup` and `network` ops. A `lookup` gives none for every key that has no row, malformed keys included (empty, too long, not a string): no such row exists, and it never raises for its key. A `network` op gives none only when the API says that a well-formed key does not exist. It raises for a malformed key before any request, because that avoids the request, with the kind its contract lists (`invalid_argument` for an IBGE code, `invalid_input` for a date; C-ERR-2). DEC-24.

| Language | No result | Optional option value |
|---|---|---|
| TS | `null` (never `undefined`) | `?:` property |
| Python | `None` | keyword default |
| Java | `Optional<T>` (never `null` returned) | builder default |
| PHP | `null` (`?T` return type) | named-arg default |
| C# | `T?` (nullable reference types on) | `{Op}Options` property default |
| Go | `(T, false)`, or a nil `*T` when the function can also fail (C-ERR-5); in a record field, a nil `*T` | option not passed |
| Rust | `Option<T>`, inside `Result` when the function can also fail (C-ERR-5) | `Default` |
| Ruby | `nil` | kwarg default |
| Dart | `null` (`T?`) | named param default |
| Elixir | `nil`, inside `{:ok, nil}` when the function can also fail (C-ERR-5) | keyword default |

- **C-NULL-2.** Lists are never null: an empty list means none matched. List results are sorted ascending by the record's code or key (string order on the canonical code), unless the function's doc states another order. Cases compare lists in order.
- **C-OPT-1.** Unknown option keys raise `invalid_argument` wherever the language lets a caller pass one: TS, Python, Ruby, PHP, Dart maps and Elixir keyword lists check keys at runtime. In TS this matters because `{ mod: "strict" }` type-checks only under strict settings and would otherwise silently give the permissive answer. Any key the function does not declare is unknown, also on a function with no options. Such a function has no options parameter, so its library signature cannot receive a key; the JSON boundary (eval adapter, CLI, MCP) rejects undeclared keys for it (`cpf.parse` with `{ "mode": "strict" }`) and never drops them silently. Exception: in languages whose options are native named arguments (Python keyword-only args, Ruby kwargs, PHP named args), an unknown option name is a call error the language raises itself (`TypeError`, `ArgumentError`, `\Error`) before the function runs; that is allowed and is the only native exception C-ERR-6 permits. Static languages and Dart named parameters cannot express the case at all (a compile error). A field that a record argument does not have (`pixCode.build` with `ammount`) is an unknown key too: same error, same exceptions. Its conformance cases carry the tag `unknown-option`, and those languages report `n/a`. A bad option **value** still raises `invalid_argument` everywhere it can be written.
- **C-OPT-2.** An option with a wrong value of the right type (`mode: "loose"`), or a value of the wrong type in a dynamic language (`obfuscate: "yes"`), raises `invalid_argument` in every language where it can be passed. Where the language itself rejects a wrong type on a typed parameter before the function runs (PHP `strict_types` raises `\TypeError`), that native error is allowed, under the same carve-out as C-OPT-1, and the case reports `n/a` for that language.

## 5. Input normalisation

Normalisation is the first check on the value in every function that takes an identifier (options and other arguments come before it, C-SIG-12), in this order. It is a spec step with rule ids (`C-NORM-n`), so the Lean model and the oracle run the same steps.

- **C-NORM-1. Identifiers are strings, never integers.** Signatures take `string`. A value that is not a string (null, undefined, nil, a number, a list) or a byte string that is not valid UTF-8 is not a value: predicates return `false`, a `lookup` gives none for its key (C-NULL-1), every other function raises `invalid_input`. Each package checks this on entry, so no `NullPointerException`, `TypeError` or `ArgumentNullException` escapes (C-ERR-6). In Java and C# the parameter accepts null and carries no non-null annotation. Leading zeros are significant. Letters can appear (CNPJ since 07/2026, NFS-e positions 41 to 49, RG SP `X`, plates, VIN, passport). Dynamic languages: a number passed as the value is `invalid_input` (format/parse/inspect) or `false` (isValid). We do not convert numbers, because `int` drops leading zeros. DEC-10.
- **C-NORM-2. Trim.** Strip leading and trailing characters of the Unicode `White_Space` property, exactly: U+0009 to U+000D, U+0020, U+0085, U+00A0, U+1680, U+2000 to U+200A, U+2028, U+2029, U+202F, U+205F, U+3000. Not U+FEFF, not U+001C to U+001F. Built-in `trim` differs by language (Java and PHP keep U+00A0, JavaScript strips U+FEFF, Python strips U+001C to U+001F), so every package uses one shared helper with this list. Conformance cases cover U+0085, U+00A0, U+3000, U+FEFF and U+001C.
- **C-NORM-3. Mask characters.** Each domain declares its separator set in its contract (`separators`), e.g. CPF `.` `-`; CNPJ `.` `/` `-`; CEP `.` `-`; phone `(` `)` `-` and space. A `+` is never a separator: a domain that accepts a prefix such as `+55` states it as its own rule (phone.R9), so `+1 (2)99999-9999` cannot slip through as a Brazilian number. Normalisation removes every separator in that set, at any position, any number of times. The ASCII space is a separator in every identifier domain. Any character that is not a separator and not in the domain's alphabet makes the value invalid. We do **not** strip "all non-digits". DEC-11.
- **C-NORM-4. Digits are ASCII `0`-`9` only.** Other Unicode decimal digits (Arabic-Indic, Devanagari, fullwidth `０`-`９`, mathematical digits) are invalid characters. No NFKC. Implementations test `'0' <= c <= '9'` (or the class `[0-9]`), never `\d`, `isdigit`, `isDigit`, `Character.isDigit` or `int()` on the value, which accept other digits in Python, Java, .NET and Rust's `regex`. DEC-12.
- **C-NORM-5. Letter case.** In every domain whose canonical form uses upper-case letters (CNPJ, plates, VIN, passport, RG SP `X`, NFS-e key), ASCII `a`-`z` are upper-cased in one global step, after C-NORM-3 and before any other check: `12.abc.345/01de-35` = `12.ABC.345/01DE-35`, `abc1d23` = `ABC1D23`. Only ASCII is folded; any other letter stays an invalid character. `parse`, `format` and `generate` return upper case. Pix EVP keys are the exception: the source writes them lower-case and their doc defines their case. Domains where the source defines no case (email local part, text functions) say so in their doc. DEC-13.
- **C-NORM-6. Canonical form** = the value after C-NORM-2 to C-NORM-5, with no separators: `52998224725`, `12ABC34501DE35`, `ABC1D23`. `parse` returns it. `generate` returns it unless `formatted: true`.
- **C-NORM-7. No implicit padding.** A value shorter than the domain's length is invalid. Where a source defines padding (today only RENAVAM, 9 to 11 digits, DEC-42), the domain states it as its own rule with a rule id, and only that domain pads.
- **C-NORM-8. Length cap (runs before C-NORM-1 to C-NORM-7).** An input of more than 256 Unicode code points, counted on the raw input before trim, is rejected before any other work on the value, to bound cost in the CLI, MCP and fuzzing. `isValid` returns `false`; a `lookup` gives none for its key (C-NULL-1); others raise `invalid_input`. Count code points, not bytes or UTF-16 units: Go `utf8.RuneCountInString`, Java `codePointCount`, C# `EnumerateRunes().Count()`, JS `[...s].length`, Dart `runes.length`, PHP `mb_strlen`, Elixir `length(String.codepoints(s))`, Python and Ruby `len`/`length`, Rust `chars().count()`. Conformance cases sit at 256 and 257 code points, one of them with astral characters.
- **C-NORM-9.** UF arguments and options: two ASCII letters, case-insensitive (`sp` = `SP`), trimmed. The 27 codes: AC, AL, AP, AM, BA, CE, DF, ES, GO, MA, MT, MS, MG, PA, PB, PR, PE, PI, RJ, RN, RS, RO, RR, SC, SP, SE, TO. Unknown UF -> `invalid_argument`. A UF is a parameter, not data, so case is relaxed here on purpose. A UF is a `string` in every language, never a typed enum, so `"sp"` can be passed; record fields that hold a value from a closed set (`format: "mercosul"`) are strings too, with the values listed in the doc (DEC-25).
- **C-NORM-10. Accent and case folding**, only where a doc asks for it (`municipality.getCodeByName`, `text.removeAccents`, `text.capitalize`). Accents fold by this table and nothing else: `á à â ã ä` → `a`, `ç` → `c`, `é ê` → `e`, `í` → `i`, `ó ô õ` → `o`, `ú ü` → `u`, and the same for the upper-case letters (`Á` → `A`, …, `Ç` → `C`). No Unicode normalisation: a decomposed letter (base plus combining mark) does not fold, and the mark stays an ordinary character. Case uses simple, locale-free mapping: ASCII `A`-`Z` ↔ `a`-`z` plus the letter pairs of the table (`Á` ↔ `á`, …). No Turkish or other locale rules. DEC-77.

## 6. Strict and permissive modes (DEC-65)

- **C-MODE-1.** Only the predicates listed below take `mode`; no other kind does (DEC-70). Values: `permissive` (default) and `strict`. Adding `mode` to another predicate needs a new `DEC-n`.

| Function(s) | `permissive` (default) | `strict` | Basis |
|---|---|---|---|
| `voterId.isValid` | UF 01 (SP) or 02 (MG) with remainder 0: accept check digit 0 or 1 | Remainder 0 gives 1 only | DEC-65; `dr-a4` (Tier 2) |
| `vin.isValid` | Length 17, alphabet `[A-HJ-NPR-Z0-9]`, model-year code at position 10. No check digit | Also ISO 3779 check digit at position 9 (weights 8,7,6,5,4,3,2,10,0,9,8,7,6,5,4,3,2; mod 11; 10 -> `X`) | DEC-65; Res. CONTRAN 968/2022 (`cited`, via `dr-a10`) |
| `pixKey.isValid` (phone keys; `getInfo` requires a value valid in the default mode, C-SIG-6) | E.164 syntax `+55` + 2-digit area code `[1-9]{2}` + 9 + 8 digits | Area code must be one of the 67 active DDDs | DEC-65; `dr-a15` |
| `ie.isValid` (`ie.parse` and `ie.format` always accept every variant in circulation) | Accept every format variant still in circulation for the UF (BA 8 or 9, PE 9 or 14, RN 9 or 10, TO 9 or 11, MT 9 to 11, SP industrial or rural) | Accept only the variant(s) the current source issues today. For a UF whose current variant is on hold (DEC-59: MT, MS, PA), `strict` raises `unsupported` whatever the value (C-SIG-1) | DEC-65, DEC-59, DEC-70 |

- **C-MODE-2.** Permissive never rejects a value that strict accepts. (Conformance property and Lean lemma: `strict ⊆ permissive`.)
- **C-MODE-3.** `generate` ignores `mode` and always produces values valid under `strict`.
- **C-MODE-4.** Product rules that reject numbers issued today (MA prefix 12, GO prefixes, AL type digits, TO type codes, AM all-zero base) are **not** modes. Each is a rule with its own id and is on or off in the spec by a `DEC-n`, so every language behaves the same. See DEC-59 and the IE doc.

## 7. Provenance

- **C-PROV-1. Function provenance** (catalog field `provenance`):
  - `official`: every normative rule of the function rests on a Tier 1 source (law, decree, resolution, normative instruction, government manual, STF ruling) **whose text we read** (`read`). A Tier 1 source we only know through a citation does not earn the label.
  - `unverified`: the function's behaviour doc is pending (C-PROV-6). No label is claimed.
  - `consensus`: at least one rule rests on Tier 2 only (open-data validators, acquirer or ERP docs, SINTEGRA printouts, secondary guides) (DEC-51).
  - `none`: the function has no normative rule; its behaviour is our convention (text helpers, generator randomness aside from validity).
  Display names (PT-BR / EN): `official` oficial / official; `consensus` consenso / consensus; `none` sem fonte normativa / no normative source; `unverified` não verificado / unverified.
  The function's provenance is computed from the rule table of its behaviour doc: the weakest of its normative rules, where a rule counts as `official` only if it is `official` and `read`. `spec/tools/catalog.py` computes it and fails when the catalog disagrees. Rules marked `convention` (normalisation, error behaviour, product choices such as rejecting all-same digits where no source requires it) are listed in the docs as conventions and do not lower the label.
- **C-PROV-2. Source status** (catalog `sourceStatus`, also per rule in docs): `read` (we fetched and read the text), `cited` (a secondary source cites the document; we have not read its text), `unconfirmed` (no source found that states the rule; the rule is our best reading and is marked so in docs). A function's `sourceStatus` is the weakest status of its normative rules; it is null while the doc is pending.
- **C-PROV-3. Case source kinds** (spec `cases[].source.kind`): `official` (printed in a Tier 1 document), `secondary` (printed in a Tier 2 source, or a real document number published by an authority, e.g. an STF process number), `derived` (computed by us from a cited rule; never a source of truth), `model` (generated by the Lean oracle), `convention` (non-normative behaviour fixed in this file). A case with no `source` fails CI.
- **C-PROV-4.** Every rule cites `source id + locator` (article, page, section, question number). Source ids live in [`../catalog/sources.json`](../catalog/sources.json).
- **C-PROV-5.** Docs, CLI `--help` and MCP descriptions show the provenance label. Consensus functions say in one line what the consensus rests on.
- **C-PROV-6. Doc status** (catalog field `doc`). `written`: the behaviour doc specifies the function, its row in the doc's Functions table is complete, and it may be implemented. `pending`: in scope, but not specified yet. A pending function claims no signature, output shape or provenance (`provenance: unverified`, `sourceStatus: null`); its listed sources are leads. Its row in a domain doc, if any, says **pending** (PT-BR **pendente**). Data tables, CLI commands and MCP tools follow the same rule; the CLI commands and MCP tools are all pending today.

## 8. Network operations

- **C-NET-1.** Async where the platform is async: TS (`Promise`), Dart (`Future`), C# (`Task`, method name suffix `Async`), Elixir (plain call, the BEAM schedules). Sync in Python, Java, PHP, Go (`context.Context` first argument), Ruby, Rust (`ureq`, blocking). DEC-14.
- **C-NET-2.** Every client takes `baseUrl`, `timeout` (default 10 s; Go `time.Duration`, Java and Rust `Duration`, C# `TimeSpan`, Dart `Duration`, Python, PHP and Ruby seconds as a number, TS and Elixir milliseconds as an integer; `retryAfter` uses the same type; contracts and cases write both in seconds), `userAgent` (default `brasil-interface/<version>`) and, where needed, `apiKey`. A `timeout` of 0 or less raises `invalid_argument`. `baseUrl` is a string, and in C# a `System.Uri`. It must be an absolute `http` or `https` URL with a host: anything else (no scheme, a relative path, another scheme, an empty string) raises `invalid_argument` before any request. It holds only the characters U+0021 to U+007E, so a space, a control character, a line break or a letter outside ASCII also raises `invalid_argument` before any request; the caller percent-encodes them. A port in it is 1 to 65535, else `invalid_argument` before any request. One final `/` on `baseUrl` is dropped. `userAgent` holds only printable ASCII (U+0020 to U+007E) and at least one character that is not a space: anything else, an empty string included, raises `invalid_argument` before any request. A line break in it would start a header of the caller's choice. DEC-98. C# does the same with the `Uri`: a relative `Uri` or one with another scheme raises `invalid_argument` (check `IsAbsoluteUri` first, because `AbsoluteUri` throws on a relative one), and the final `/` that `AbsoluteUri` adds after a bare host is dropped. DEC-97. The MCP tool `api_call` does not take `baseUrl`: its schema leaves the option out, and a call that sends it raises `invalid_argument` before any request. Otherwise a tool call could reach any host from the user's machine, `localhost` and private addresses included. The CLI keeps `--base-url`. DEC-93.
- **C-NET-5. Client options type.** `baseUrl`, `timeout` and `userAgent` are the client options. Each `apis` package has one type for them, in its root, used by every network function: `ClientOptions` in TS, Java, C# and Rust, and in Go one `Option` type with `WithBaseUrl`, `WithTimeout` and `WithUserAgent`. There is no alias or copy per function. The other languages pass options by name and need no type. A network function with an option of its own (`apiKey` included) gets its own options type, named as for any other function (`naming.json` `optionsType`), which includes the client options. When the option is added to a function already released, a call that passes only client options must still compile: TS extends `ClientOptions`; Java and C# keep the `ClientOptions` overload; Go makes `{Op}Option` an interface that `Option` also satisfies; Rust takes `impl Into<{Op}Options>` with `From<ClientOptions>`. DEC-95. No global configuration.
- **C-NET-6. No redirects.** Clients never follow a redirect: any 3xx raises `upstream`, with no retry. Most HTTP libraries follow redirects by default, so each client turns that off. DEC-96.
- **C-NET-3.** Clients never retry non-idempotent calls. GET retries: at most 2, on `network`, `timeout`, 502, 503, 504, waiting 1 s before the first retry and 2 s before the second; honour `Retry-After` on 429 by raising `rate_limited` (no silent sleep). The limit is on the client's own retries: when the platform's HTTP library sends a GET again by itself, because the server closed the connection with no reply, that is not one of them. A client turns such a resend off where the library has a switch for it. DEC-99. Both forms of `Retry-After` (delta-seconds and HTTP-date) are accepted and exposed as `retryAfter` in seconds. A date in the past gives 0. Text in neither form gives no `retryAfter`.
- **C-NET-4.** No network call from `core`. `cep.getAddressInfo` and `cep.getInfoByAddress` keep their ids but ship in `apis` (DEC-3).

## 9. Versioning

- **C-VER-1.** Independent semver per package, plus a `SPEC_VERSION` constant naming the spec version the package implements. Packages adopt a new spec version in their own release; adopting a spec minor is at least a package minor.
- **C-VER-2. Spec semver** (`spec/VERSION`):
  - major: a signature, option name, error kind or canonical form changes, or a function is removed;
  - minor: new functions, new options, a rule change that follows a change in the law or source (the change log cites the act), new data release;
  - patch: doc, citation or case fixes that change no output; and a rule corrected to match the source it already cites (output changes; the change log names the source).
  Lifting a hold (a call that raised `unsupported` now returns a value) is minor. A new error kind stays major, because callers match the kind set exhaustively.
  A rule change that follows the law is minor on purpose: tracking the law is the product's promise. The change log entry names the act and the date it takes effect. DEC-15.
- **C-VER-3.** Data tables carry their own `dataVersion` (source publication date, or the date the source says its data describes) and ship inside `core`. Each large table is a generated module that only the domains reading it load, so nobody else pays for it. There is no separate data package. A new data release is a minor of `core`. DEC-92.
- **C-VER-4.** A language package's major version moves only when its public API breaks, independent of the spec version.
- **C-VER-5. Deprecation.** A function or option is deprecated in a minor (catalog field `deprecated: { since, replacedBy, removeIn }`, a warning in docs and CLI help) and removed no earlier than the next major. Rule ids are never reused.

## 10. Documentation language

- **C-DOC-1.** Every behaviour doc, summary and rule text exists in PT-BR and EN. **PT-BR is normative**: if the two differ, PT-BR wins and the EN text is a bug. DEC-16.
- **C-DOC-2.** Quotes from laws stay in Portuguese in both docs, in quotation marks, with the act, article and page. The EN doc adds a translation after the quote.
- **C-DOC-3.** Both docs carry the same rule ids, examples and case table. CI compares the rule id sets.
- **C-DOC-4.** Error messages from the libraries are English only (C-ERR-3); the docs list each `kind` with a PT-BR explanation.
- **C-DOC-5.** Plain words, short sentences, no em dashes. Generated docs inherit this.

## 11. Behaviour docs

Each domain has `spec/domains/<domain>/rules.pt-br.md` and `rules.en.md`, written to [`behaviour-doc-template.md`](behaviour-doc-template.md). A behaviour doc is the plain-words version of what the contract will encode. It comes **before** the JSON contract. Every rule gets an id `<domain>.R<n>`, stable once approved: rule ids are never renumbered, only deprecated.
