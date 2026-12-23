# Shared interface contract

This is the format every function is described in, and how codegen, the Lean model and the conformance harness read it. Conventions it relies on are in [`../conventions/conventions.md`](../conventions/conventions.md). Contract choices and their rejected alternatives: [`../DECISIONS.md`](../DECISIONS.md).

```
behaviour docs (rules.*.md, rule ids)          catalog.json (scope, status)      naming.json
            │                                         │                              │
            ▼                                         ▼                              ▼
spec/domains/<d>/contract.json ───────────────► tools/codegen ──► stubs, signature pins, registry,
  rules[] + descriptors, functions[], cases[]        │              CLI commands, MCP schemas, docs data
            │                                         │
            ├──► proofs/ (Lean)  ── descriptor parity, proofs[] names, oracle check/gen/eval
            │
            └──► spec/cases/<d>.json (generated: contract cases + oracle model cases)
                         │
                         ▼
             packages/<lang>/conformance  ──► results/<lang>.json   (+ --fuzz against the oracle)
```

## 1. Files

| File | Written by | Read by |
|---|---|---|
| `spec/catalog/catalog.json`, `spec/catalog/functions/<area>.json`, `spec/catalog/data-tables/<name>.json` | Hand | codegen (which stubs exist), catalog drift tool, docs |
| `spec/catalog/sources.json` | Hand | contract lint (every cited id exists), docs sources page |
| `spec/conventions/naming.json` | Hand | codegen, naming-consistency tool, docs |
| `spec/domains/<d>/rules.{pt-br,en}.md` | Hand (behaviour docs) | humans; traceability check (rule ids) |
| `spec/domains/<d>/contract.json` | Hand, from the behaviour doc | codegen, Lean parity check, case generator |
| `spec/cases/<d>.json` | **Generated** (`make cases`) | every language harness, oracle `check` |
| `spec/schema/*.schema.json` | Hand | all of the above (lint) |

A domain's contract lists only the functions whose catalog doc status is `written` (C-PROV-6). `contract.json` never introduces a rule id that the behaviour doc does not have.

## 2. `contract.json`

Schema: [`../schema/contract.schema.json`](../schema/contract.schema.json). Top level:

```jsonc
{
  "$schema": "../../schema/contract.schema.json",
  "domain": "cpf",
  "status": "draft",                       // draft | approved (approved = maintainer review signed off)
  "specVersion": "0.1.0",
  "title":   { "pt-BR": "CPF", "en": "CPF" },
  "summary": { "pt-BR": "…", "en": "…" },
  "normalisation": { … },                  // §3
  "types": { … },                          // record types returned by inspect/lookup/list, §5
  "data": { … },                           // small tables functions read (CPF regions, voter UF codes), §5
  "constraints": [ … ],                    // validity rules on positions that are not check digits, §3
  "rules": [ … ],                          // §4, one per behaviour-doc rule id
  "functions": { "isValid": { … }, … },    // §5
  "cases": [ … ]                           // §6
}
```

There is no contract-level provenance: each function's provenance is computed from its rules (C-PROV-1) and lives in the catalog. A top-level `"$comment"` string is allowed for notes.

## 3. `normalisation`

The machine form of C-NORM-1..9 for the domain. One block per domain; a function may override with its own block only if its input is a different identifier.

```jsonc
"normalisation": {
  "separators": [".", "-", " "],           // C-NORM-3, removed anywhere
  "alphabet": "digits",                    // digits | alnum-upper | explicit list of single chars
  "positionAlphabet": { "13-14": "digits" },  // optional per-position narrowing (1-based, inclusive)
  "case": "none",                          // none | upper (ASCII a-z upper-cased first) | lower (C-NORM-5)
  "length": [11],                          // allowed canonical lengths
  "padding": null,                         // or { "from": [9], "to": 11, "rule": "renavam.R3" } (C-NORM-7)
  "printed": null,                         // or { "separator": ".", "after": [4, 7] }: a complete value must carry it at those places (DEC-122, DEC-244)
  "mask": "ddd.ddd.ddd-dd",                // d = next canonical char; * = hide the next one; other chars literal; null = no mask
                                           // or named masks: { "default": "ddd.ddd.ddd-dd", "obfuscated": "***.ddd.ddd-**" }
  "rejectAllSame": { "rule": "cpf.R5" }    // optional; must cite a rule id
}
```

With named masks, `format` uses `default`, and an option that selects another mask says so in its entry: `{ "name": "obfuscate", "type": "bool", "default": false, "mask": "obfuscated", "rule": "cpf.R8" }`. Mask chars: `d` prints the next canonical char; `*` consumes the next canonical char and prints `*`; any other char is printed as is and consumes nothing. So `***.ddd.ddd-**` on `52998224725` gives `***.982.247-**`. A mask has exactly as many `d` and `*` as the canonical length. A mask may also be a position-class selector `{ "position": 5, "digit": "ddd-dddd", "letter": "ddddddd" }` (DEC-114): the mask follows the class of the canonical char at `position` (1-based): `digit` when it is `0`-`9`, `letter` when it is `A`-`Z`. It never combines with named option masks, and `position` must lie within the canonical length.

`rejectAllSame` rejects every value whose canonical chars are all equal. PIS uses it for `pis.R6`, which names only `00000000000`: DEC-41 shows the other all-same values already fail the check digit, so the two are the same set.

`constraints` holds validity rules that are neither shape nor check digit, applied by `isValid` and by functions that need a valid value (`inspect`), not by `parse` or `format`:

```jsonc
"constraints": [ { "positions": [9, 10], "in": ["01", "02", …, "28"], "rule": "voterId.R4" } ]
```

`alphabet`, `length` and `mask` may each depend on an argument instead of being one value, for identifiers whose shape changes with it (IE per UF): `{ "argument": "uf", "cases": { "BA": [8, 9], "SP": [12] } }`. A value of the argument with no entry is `unsupported` (C-ERR-1). When one argument value allows several lengths with different masks, its mask entry is keyed by canonical length: `"mask": { "argument": "uf", "cases": { "SP": { "12": "ddd.ddd.ddd.ddd", "13": "d-dddddddd.d/ddd" } } }`. A letter that is part of the canonical form (SP rural `P`) is printed by a `d`, never written as a literal.

The trim (C-NORM-2), ASCII-only digits (C-NORM-4) and the 256-character cap (C-NORM-8) are global and not repeated per domain.

## 4. Rules and descriptors

```jsonc
{
  "id": "cpf.R3",
  "text": { "pt-BR": "DV1 (posição 10): …", "en": "DV1 (position 10): …" },
  "provenance": "consensus",               // official | consensus | convention | model | none: the doc's rule-table value
  "sources": [ { "id": "dr-a1", "locator": "section A1, CPF algorithm", "status": "cited" } ],
  "descriptor": { … },                     // optional: machine form, §4.1-4.3
  "docOnly": false                         // true = no executable content (e.g. cpf.R11); exempt from the case-coverage check
}
```

### 4.1 Generic weighted-sum descriptor (the mod-11 family)

Covers CPF, CNPJ (numeric and alphanumeric), PIS, RENAVAM, voter ID, SUFRAMA, NF-e and NFS-e keys, boleto DAC, and most IE states. **The remainder map is per rule and there is no default** (DEC-35).

```jsonc
"descriptor": {
  "type": "weighted-sum",
  "target": 10,                            // 1-based position of the check char this descriptor produces
  "inputs": [1,2,3,4,5,6,7,8,9],           // 1-based positions summed; may include earlier targets
  "charValue": "digit",                    // digit | ascii-minus-48 (CNPJ alnum: '0'=0 … '9'=9, 'A'=17 … 'Z'=42)
  "weights": [10,9,8,7,6,5,4,3,2],         // one per input, same order; written out in full, no cycle shorthand
  "productTransform": "none",              // none | digit-sum (sum the decimal digits of each product: MG IE D1, RJ/MG RG, mod-10 boleto fields)
  "modulus": 11,
  "value": "complement",                   // remainder: s mod m        -> 0 .. m-1
                                           // complement: m - (s mod m) -> 1 .. m
                                           // times10-remainder: (s * 10) mod m -> 0 .. m-1
  "map": { "10": "0", "11": "0" },         // always present; REQUIRED entry for every reachable value that is not one allowed char
  "mapWhen": [                             // optional conditional overrides, checked in order
    { "if": { "positions": [9,10], "in": ["01","02"] },
      "map": { "0": { "strict": "1", "permissive": ["0","1"] } } }
  ]
}
```

Semantics, exactly:

1. `x_i = charValue(value[inputs[i]])` on the canonical form.
2. `p_i = x_i * w_i`; if `productTransform` is `digit-sum`, `p_i = sum of decimal digits of p_i`.
3. `s = Σ p_i`; `v = value(s, modulus)`.
4. Resolve `v`: the first `mapWhen` entry whose condition holds (the chars at `positions`, joined, are in `in`) and whose map has key `v` gives the entry. Else `map[v]`. Else the decimal string of `v`, which the lint allows only when it is one char allowed at the target position.
5. A map entry is a char, a list of chars accepted in every mode, or `{ "strict": "1", "permissive": ["0", "1"] }` (C-MODE-1). Validation accepts any char of the entry for the chosen mode. **Generators always use the strict char, or the first list element** (C-MODE-3).
6. Lint (CI, `spec/tools/descriptor.py`): every reachable `v` (from `value` and `modulus`) whose decimal string is not one allowed char of the target position has a `map` entry; every map key is reachable; every map char is allowed at the target position; each strict set is inside its permissive set (C-MODE-2); `weights` and `inputs` have the same length; the target is not one of its inputs; `charValue: digit` reads only positions whose alphabet is digits. A missing entry is a spec error, never a runtime default. This closes the v1 ModAlg default bug (RO) at the format level.

Six contracts written in this format are in [`examples/`](examples/): CPF, CNPJ alphanumeric, voter ID with modes, IE RO with `{10: 0, 11: 1}`, RENAVAM with `times10-remainder` and padding, boleto bancário DAC with 43 weights and `{10: 1, 11: 1}`. They are format examples, not approved contracts, and cover `isValid` only. `spec/tools/schemas.py` validates them against the schema; `spec/tools/descriptor.py` lints their descriptors and runs their cases. That script is a format check only; the oracle is the Lean model.

Remainder maps found in the sources, all expressible here:

| Rule | `value` | `map` |
|---|---|---|
| CPF, CNPJ, PIS, SUFRAMA, NF-e key, most IE | complement | `{10: 0, 11: 0}` |
| RO IE | complement | `{10: 0, 11: 1}` |
| Boleto bancário DAC | complement | `{10: 1, 11: 1}` |
| RENAVAM, AL IE, RN IE | times10-remainder | `{10: 0}` |
| Voter ID | remainder | `{10: 0}` + `mapWhen` SP/MG `{0: strict 1 / permissive 0,1}` |
| RR IE | remainder, modulus 9 | none needed |
| SP IE | remainder, then `{10: 0}` (r mod 10) | `{10: 0}` |
| Boleto mod-10 fields, MG IE D1, RJ/MG RG | complement, modulus 10, digit-sum | `{10: 0}` |
| PE CACEPE | complement | `{10: 0, 11: 1}` (d − 10) |

### 4.2 Named standard descriptors

Fixed algorithms with no parameters to get wrong. Each has one Lean definition and one reference implementation per language.

| `type` | Used by | Definition |
|---|---|---|
| `luhn` | creditCard | ISO/IEC 7812-1 Annex B (Luhn mod 10) over all digits |
| `iso7064-mod97-10` | legalProcess, iban | `int(digits) mod 97 == 1`; check pair `98 − (int(digits + "00") mod 97)`. `reorder` param lists the positions that form the number (CNJ moves DD to the end) |
| `crc16-ccitt-false` | pixCode | poly 0x1021, init 0xFFFF, no reflection, xorout 0, over the payload up to and including `6304`; output 4 upper-case hex |
| `iso3779` | vin (strict) | weights 8,7,6,5,4,3,2,10,0,9,8,7,6,5,4,3,2; transliteration table; mod 11; 10 → `X` |

### 4.3 Custom descriptors

For rules that do not fit 4.1 or 4.2 (CNH dsc step, CAEPF +12 mod 100, CEI tens + units, AP IE p/d table, BA IE module selector, GO IE exception ranges, CNS definitive/provisional, holiday computus):

```jsonc
"descriptor": { "type": "custom", "lean": "Brasil.Cnh.checkDigits", "steps": { "pt-BR": ["…"], "en": ["…"] } }
```

`steps` repeat the behaviour doc's numbered steps. The Lean definition is the executable meaning; there is no third encoding. Descriptor parity (§7) can compare only `type` and `lean` for a custom descriptor; `steps` is prose and is reviewed by hand. A custom descriptor needs a reviewer note in the PR saying why 4.1 does not fit. If three customs share a shape, a new descriptor type is added here (minor spec version).

Selectors (one identifier, several rule sets: BA 8 vs 9 digits, boleto bancário vs arrecadação, IE per UF) are written as:

```jsonc
"descriptor": { "type": "select", "on": { "length": true } | { "positions": [3] } | { "argument": "uf" },
                "cases": { "8": [ …descriptors… ], "9": [ … ] } }
```

A value with no `cases` entry gets none of the selected rules (the other rules still apply); the shape rules decide whether it is valid at all. A case may hold `{ "type": "reject" }`: the values it selects fail the rule (boleto LD first digits, arrecadação segments).

## 5. Functions

```jsonc
"isValid": {
  "kind": "predicate",                     // must equal the catalog kind; fixes the shape (C-SIG)
  "summary": { "pt-BR": "…", "en": "…" },
  "params":  [ { "name": "value", "type": "string" } ],
  "options": [ { "name": "mode", "type": "enum<permissive,strict>", "default": "permissive", "rule": "C-OPT-2" } ],   // an enum option names C-OPT-2, the rule of a wrong value (DEC-332)
  "returns": { "type": "bool" },
  "rules":   ["voterId.R1", "voterId.R2", "voterId.R3", "voterId.R4", "voterId.R5", "voterId.R6", "voterId.R7", "voterId.R8", "voterId.R9"],
  "errors":  ["invalid_argument"],       // kinds this function may raise (C-ERR-1/2), in any language; see "Errors" below
  "oracle":  {
    "lean": "Brasil.VoterId.isValid",
    "fuzz": { "lengths": [0, 20], "classes": ["digits", "separators", "letters", "lowercase", "whitespace", "unicode-digits", "near-valid"] }
  }
}
```

Errors. `errors` lists every kind the function can raise in any language. A predicate lists only option or argument errors (C-SIG-1). A function with options, or with a record argument, always lists `invalid_argument`: an unknown key or a value of the wrong type raises it (C-OPT-1, C-OPT-2), also when nothing else can (`cpf.generate`). The return shape in Go, Rust and Elixir follows from `errors`, `params`, `options` and `returns` (C-ERR-5). A function with no options does not list the `invalid_argument` that the JSON boundary raises for an undeclared key (C-OPT-1). The lint fails a function with options that does not list it, and a case that expects a kind its function does not list.

Canonical types (codegen maps each to the language type through `naming.json`):

| Type | Meaning | JSON in cases |
|---|---|---|
| `string`, `bool`, `int` | as named; `int` is a safe integer, -(2^53 - 1) to 2^53 - 1, so it is exact in every language including TS; a value outside raises `out_of_range`, unless a domain rule sets a tighter range: then that rule's kind applies to every value outside its range (`date.R16`, `bcbSgs.R1`: `invalid_argument`). An `int` is a whole number: a language with one number type cannot tell `2026.0` from `2026` and accepts both, and a language with a separate float type may reject `2026.0` with `invalid_argument` | string, bool, number |
| `decimal` | exact decimal, never binary float | string `"1234.56"` |
| `date` | calendar date, no time zone: an ISO string `YYYY-MM-DD` in every language, checked by the library (C-SIG-10) | string `"2026-12-20"` |
| `uf` | a `string` in every language, validated at runtime against the 27 UF codes (C-NORM-9); never a typed enum | string |
| `enum<a,b,…>` | closed set, for option values only (C-NAME-4); values are lowerCamel ASCII (`viaCep`), so every language can map them; record fields with a closed set of values are `string` (C-NORM-9) | string |
| `record<Name>` | a type from `types`. As an argument, `null`, a list or any other value that is not an object raises `invalid_argument` naming the argument (C-ERR-3) | object, lowerCamel fields |
| `list<T>`, `optional<T>` | list (never null, C-NULL-2), value or none (C-NULL-1) | array, value or `null` |

An `inspect` function that only reads a `data` table says how in `lookup`, so it needs no hand-written code: `"getInfo": { …, "lookup": { "table": "ufCodes", "key": [9, 10], "field": "uf" } }`. The key is the canonical chars at those 1-based positions, joined; the result is `{ <field>: table.values[key] }`. With `keyField`, the key itself is returned too: `"lookup": { "table": "regions", "key": [9], "keyField": "fiscalRegion", "field": "states" }` gives `{ fiscalRegion: "7", states: [] }`. A constraint on the same positions must list the same keys as the table (the lint checks it). The function first requires a valid value (C-SIG-6). A key with no row is a spec error the lint catches, not a runtime case.

`types` and `data` are plain JSON. `types` maps a record name to its fields and their canonical types (`"CpfInfo": { "fiscalRegion": "string", "states": "list<string>" }`). A record name must not equal a domain's class name or another record's name in the same package (C-NAME-7); the lint checks it. `data` holds the small tables an `inspect` or `lookup` function reads, keyed by name, each with the rule that defines it: `"regions": { "rule": "cpf.R6", "values": { "1": ["DF", "GO", "MS", "MT", "TO"], …, "5": [], … } }` (an unconfirmed row holds an empty value, never a guess: DEC-76). Codegen, the oracle and docs read the table from here, so no language retypes it. A table name does not repeat the domain (`regions`, not `cpfRegions`), because generated names already carry it (`CPF_REGIONS`). A table too large to read in a contract lives in its own file ("Data tables" below). Tables whose rows change with the law (holidays, DDDs) carry `validFrom` and `validUntil` per row (C-SIG-11); the first one, the holiday table, has its columns fixed in the `date` doc and enters this format (and the schema) with that doc.

Row tables. A table whose rows have several columns (holidays) is `{ "rule", "columns": [...], "rows": [[...], ...] }`: dates as ISO strings, an absent value as `null`. A table whose rows change with the law carries `validFrom` and `validUntil` columns (C-SIG-11).

Data tables. A table too large for a contract (municipalities) lives in `spec/data/<name>.json` (schema [`data.schema.json`](../schema/data.schema.json): `id`, `dataVersion`, `sources`, `licence`, `rule`, `columns`, `rows`) and the contract names it: `"data": { "municipalities": { "table": "data.municipalities", "rule": "municipality.R8" } }`. Codegen embeds the table in `core` as a generated module that only the domains reading it load (C-VER-3).

Table lookup. A `lookup` or `list` function that reads a table says how: `"tableLookup": { "table": "municipalities", "match": [ { "param": "name", "column": "name", "fold": "C-NORM-10" }, { "param": "uf", "column": "uf", "fold": null } ], "returns": "record<MunicipalityInfo>" }`. `match` entries are ANDed; `fold` names the normalisation both sides go through before comparing: a convention (`C-NORM-9` for a UF, `C-NORM-10` for accents and case) or a domain rule that defines more (`municipality.R3`: trim, collapse spaces, then C-NORM-10), or `null` for an exact match; `returns` is a record type (fields named after columns) or one column. No match gives none (C-NULL-1).

Network functions. A `network` function adds `"request": { "method": "GET", "url": "https://host/path/{param}", "query": { "name": "{param}" } }` and `"response": { … }` (how the upstream says "no result", and which body path fills each record field). Its cases replay recorded exchanges: `"fixture": "<name>"` points to `spec/domains/<d>/fixtures/<name>.json` (schema [`fixture.schema.json`](../schema/fixture.schema.json)), a list of `{ request, response }` in call order, so a call split into several requests replays in sequence. The harness serves the responses and fails the case if the requests differ, or if the function makes a request past the end of the list; an empty list means the call must raise before any request. A fixture whose replies were not recorded from the live service has a name ending in `-synthetic`. CI never calls the network (DEC-82).

Positional records. A `parse` or `inspect` function may add `lengths` (the canonical lengths it accepts; any other is `invalid_input`), `validity` (the op of the predicate whose rules run first, so `getInfo` fails exactly where `isValid` is false) and `extract` (per variant, each output field with its 1-based `positions`, and optional `decimalPlaces`, `when` and `rule`). `boleto` uses all three.

`fuzz.classes` must include `separators`, `letters`, `whitespace` and `unicode-digits` for every identifier domain. An oracle that generates none of them misses the normalisation bugs that matter most in practice.

## 6. Cases

Schema: [`../schema/cases.schema.json`](../schema/cases.schema.json).

```jsonc
{
  "id": "cpf.isValid.0007",                // stable; never reused
  "fn": "cpf.isValid",
  "args": ["111.444.777-35"],
  "options": {},
  "expect": { "returns": true },
  "rules": ["cpf.R3", "cpf.R4"],
  "source": { "kind": "secondary", "id": "dr-a1", "locator": "section A1, test vectors" },
  "tags": ["masked"]
}
```

`expect` is exactly one of:

| Key | Meaning |
|---|---|
| `returns` | Deep-equal to this JSON value (records by lowerCamel field, `null` = none) |
| `error` | `{ "kind": "invalid_input" }`; the harness checks the kind and the error type (C-ERR-6) |
| `matches` | Result is a string matching this regex (ECMAScript subset: no lookbehind, no backreferences) |
| `property` | `{ "name": "generateIsValid" }`: a named property from §7. Its inputs are the case `args`, if any, plus 100 values from the domain's `generate` (the runner fixes the count); the case `options` apply to the function in `fn`. Round trips and "every generated value is valid" are properties, not separate case kinds |

A behaviour-doc example row with two expectations ("matches `^…$` and `isValid` true") becomes two cases: one `matches`, one `property: generateIsValid`.

Reserved `tags` (any other tag is free text):

| Tag | Meaning |
|---|---|
| `dynamic-only` | The case passes a non-string or a missing argument (C-NORM-1). A statically typed language cannot express it and reports `n/a` |
| `bad-option-value` | The case passes an option value outside its enum (C-OPT-2). A language whose options are typed enums reports `n/a` |
| `unknown-option` | The case passes an option name the function does not have, also to a function with no options, or a record field the type does not have (C-OPT-1). The library of a static or named-argument language cannot receive such a key, but its eval adapter can, and rejects it with `invalid_argument`, so the case runs. An adapter that refuses the whole request instead (Rust) reports `n/a` |
| `library-resend` | The case counts the connections of one call, and the platform HTTP library sends a GET again by itself, with no switch to turn that off (C-NET-3). Only such a resend inside that library counts: a language whose own client code retries does not report `n/a` |
| `unconfirmed` | The expected value rests on a row marked unconfirmed in the doc. A source change must revisit it |

`n/a` is not a skip: each language lists the reserved tags it cannot express, and the runner counts only those cases as `n/a`. It refuses a package that lists any other tag, or `unconfirmed`.

`source.kind` is one of `official`, `secondary`, `derived`, `model`, `convention` (C-PROV-3). `official` and `secondary` need `id` (a `sources.json` id) + `locator`; `derived` needs `rule` (a rule id); `model` needs `generator` (the oracle command and seed); `convention` needs `rule` (a C-* or DEC-n id). CI rejects a case without a valid source.

Cases live in the contract. `make cases` writes `spec/cases/<d>.json` = contract cases + `lake exe oracle gen <d>` model cases (every remainder branch of every descriptor, boundaries, all-same values), sorted by id. The generated file is committed and checked by `check-generated`.

## 7. Oracle hooks

The Lean project exposes one executable, `oracle`, with four commands. All speak JSON. CI builds it once per run and shares it with every language job as an artefact, so the fresh-vector gate needs no Lean toolchain per language.

| Command | In | Out | Used by |
|---|---|---|---|
| `oracle check spec/cases` | case files | non-zero exit on any case the model disagrees with | `spec` CI job. An `official` case that fails stops the line (model or reading is wrong) |
| `oracle gen <domain>` | contract | `model` cases | `make cases` |
| `oracle eval` | JSON lines on stdin: `{"fn":"cpf.isValid","args":["…"],"options":{}}` | JSON lines: `{"returns": true}` or `{"error":"invalid_input"}` | harness `--fuzz`, fresh-oracle gate (10k inputs, new seed per CI run), nightly cross-language differential |
| `oracle describe <domain>` | n/a | the descriptors of the Lean instances, as JSON | **descriptor parity**: CI diffs it with `contract.json` `rules[].descriptor`. The Lean code and the JSON cannot drift |

Named properties for `expect.property` (checked by the runner on every language; for CPF, `validIffValidFormatted` and `allSameRejected` are also Lean theorems): `formatParseRoundTrip`, `validIffValidFormatted`, `generateIsValid`, `strictImpliesPermissive`, `normalisationIdempotent`, `allSameRejected` (where the domain has `rejectAllSame`).

## 8. How each consumer reads it

**Codegen** (`tools/codegen`):
1. Load the catalog (`catalog.json` joined with `functions/<area>.json`), keep `status: ship` and `doc: written`. Those functions are generated from their contract whether it is `draft` or `approved`; `approved` gates a release, not generation. Held and pending functions get nothing.
2. From `functions.<op>`: build the signature from `kind` (C-SIG table), `params`, `options`, `returns`; names from `naming.json`.
3. Emit per language, regenerated and checked by `check-generated`: signature pin, registry entry mapping `domain.op` to the native callable and its JSON adapters, error enum from C-ERR-1/2, CLI subcommand, MCP tool schema entry (tool chosen from the function's kind, C-NAME-6; `api_call` leaves out `baseUrl`, C-NET-2), docs page data.
4. Scaffold, once: `make scaffold` writes a stub body ("not implemented", kind `unsupported`) for a function that has none and never overwrites an existing body. Bodies are hand-written; everything in step 3 is generated.
5. Fail on: a written function with no contract entry; an option without a default; an error kind outside C-ERR; a `kind` mismatch with the catalog.

**Lean model** (`proofs/`):
1. Hand-written per domain, using the generic `WeightedSum` structure that mirrors §4.1 (one generic mod-11 library).
2. `oracle describe` must equal the contract descriptors (parity).
3. R5-style rules (all-same rejection) are separate predicates, so the model says exactly what the rule says.

**Conformance harness**: one shared runner and one shared fuzzer for all languages, over the `oracle eval` protocol.
1. Every package ships an eval program that speaks the `oracle eval` JSON-lines protocol: it resolves `fn` in the generated registry, converts JSON args with the canonical-type adapters, calls, and prints `{"returns": …}`. Only the library's own error type becomes `{"error": kind}`; any other exception is a crash, so C-ERR-6 is tested.
2. The runner reads `spec/cases/<d>.json` (no copies in the monorepo), sends each case to the eval program and compares (strings exact; records deep-equal by lowerCamel field; `null` = none; errors by kind).
3. It writes `results/<lang>.json`: `domain.op -> pass | fail | missing | n/a` (n/a only for the reserved tags of §6 the language declares), with zero skips.
4. The fuzzer draws inputs from `oracle.fuzz`, sends each to the language's eval program and to `oracle eval`, and fails on any difference.

**Spec self-check** (spec CI, `spec/tools/descriptor.py`): before any language exists, the contracts answer their own cases. The script evaluates normalisation, `weighted-sum`, `select` and `reject` descriptors, masks, `parse`, `lookup` and `tableLookup` from the contract alone. Where a rule is not data (currency words, Easter and the holiday table, the Pix BR Code, boleto fields and due date, the BCB SGS and IBGE clients) a reference evaluator in `spec/tools/reference/` answers, and network cases replay their fixtures through the same harness rules as above. A case it answers differently fails CI. `generate`, `property` and `matches` cases and `custom` descriptors are left to the oracle.

**Traceability check** (spec CI): every behaviour-doc rule id appears in the contract; every non-`docOnly` rule has at least one case; every case's rules exist; PT-BR and EN docs have the same rule ids (already enforced by `spec/tools/catalog.py` for every doc in the catalog).
