# Contract decisions for Pietro

Phase 2 draft. Each entry: what I chose, the alternative I rejected, and why. Where it lands: the rule id in `conventions/conventions.md` (C-…), `interface/contract-format.md` (§…) or a behaviour doc. Reply on the PR with the DEC number; anything you override, I change in the spec and in every doc that depends on it.

D0 to D20 from `reports/phase1/summary.md` are applied as recommended. Section 3 lists the ones whose reading I had to interpret.

## 1. Look at these first

| # | Decision | Why it matters |
|---|---|---|
| DEC-13 | Letters are case-sensitive as the source writes them: lower-case `a`-`z` in a CNPJ, plate, VIN, passport or RG `X` is **invalid**, not upper-cased | Follows D13 ("uppercase input only") and applies it to every domain for consistency. Hostile for plates (people type `abc1d23`). The alternative is one global "upper-case first" step. I lean to normalising, but D13 says reject, so the spec rejects until you say otherwise |
| DEC-4 | `format` and `parse` check shape only, never check digits | Decides whether `cpf.format("12345678900")` returns `123.456.789-00` or raises |
| DEC-11 | Normalisation removes only the domain's declared separators plus space; any other character makes the value invalid | Decides whether `"CPF: 529.982.247-25"` or `"529_982_247_25"` is valid. brazilian-utils and v1 strip every non-digit |
| DEC-10 | Identifiers are strings only; a number passed in a dynamic language is invalid | Breaks the brazilian-utils habit of accepting `52998224725` as an int |
| DEC-3 | `cep.getAddressInfo` and `cep.getInfoByAddress` keep their ids but ship in `apis`, not `core` | Two of brazilian-utils' core 40 are network calls; `core` stays offline with zero deps |
| DEC-2 | Three new holds not listed in D9: `bankAccount.isValid`, `certidao.isValid`, `certidao.generate` | No rule for them in any Phase 1 source. Shipping means inventing one |
| DEC-1 | "Full CPF family" read as every op of `cpf` **plus** every op of its mod-11 siblings `cnpj`, `pis`, `cnh`, `voterId`, `renavam` (51 functions documented, not 45) | Superset of both readings of the task; costs 11 extra functions |
| DEC-19 | CPF all-same rejection (`111.111.111-11`) is a consensus **rule** (`cpf.R5`), encoded as its own predicate in Lean and the oracle | Summary impact 4 asked rule vs convention. The deep research states it, so it is a rule with a source |
| DEC-18 | `phone.isValid` always checks the 67 DDDs (no `mode`); only Pix phone keys get the D18 strict/permissive split | D18 names Pix keys only. A phone validator that accepts DDD 10 would surprise users |
| DEC-15 | A rule change that follows a change in the law is a **minor** spec version, not major | Major would be honest about behaviour change but would force a major bump in 10 packages several times a year |

## 2. All contract decisions

### Scope and catalog

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-1 | Phase 2 docs cover the core 40 plus every op of `cpf`, `cnpj`, `pis`, `cnh`, `voterId`, `renavam` (`docsPhase2` flag in the catalog) | Only `cpf.*` (5 functions) | "CPF family" means the mod-11 family in design §11.4. Covering both readings cost 11 functions |
| DEC-2 | `bankAccount.isValid`, `certidao.isValid`, `certidao.generate` are `hold (D9)` | Ship as consensus from v1 or brazilian-utils code | D9 ships consensus only where a Tier 2 source exists. None of the reports has one (CNAB layouts are per bank and unread; the CNJ matrícula DV text is not in the shards). Code from other libraries is not a source |
| DEC-3 | `cep.getAddressInfo`, `cep.getInfoByAddress` live in `apis` with `package: "apis"` in the catalog | Keep them in `core` as brazilian-utils does | Design §6: `core` is offline with zero runtime deps. Keeping the ids keeps the coverage table one-to-one with brazilian-utils |
| DEC-21 | Standards bodies (ISO, GS1, ISBN International, WHATWG, EMVCo, FEBRABAN) are labelled `consensus`, not `official` | A third label `standard` | D0 defines `official` as Brazilian government Tier 1. A third label adds a value every consumer must handle, for a distinction the source column already shows |
| DEC-22 | `licensePlate.convertToMercosul` ships as `consensus` (Anexo II of Res. 969/2022 not extracted) | Hold until Anexo II is read (summary impact 19) | D0 ships consensus rules with a label. It is in brazilian-utils' core 40, and the 0→A … 9→J mapping is uniform across the sources we have |

### Signatures and kinds

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-4 | `format`/`parse` check shape only (C-SIG-2) | `format` requires a valid check digit | One function (`isValid`) answers validity. Forms often show a typed value formatted next to an "invalid" message. Round trips stay simple to state and prove |
| DEC-5 | No as-you-type partial formatting (C-SIG-4) | Progressive masking like brazilian-utils JS | A UI concern with no single right answer across 10 languages. Can be added later as `formatPartial` without breaking anything |
| DEC-6 | `generate` has no `seed` (C-SIG-5) | `seed` with a shared PRNG spec so every language returns the same value | A cross-language PRNG is a spec of its own. Generators are tested by properties (`satisfies isValid`) and the Lean theorem quantifies over all seeds |
| DEC-23 | Predicates never raise for the value, but do raise `invalid_argument` for a bad option or UF (C-SIG-1, C-ERR-1) | Return `false` for everything | `ie.isValid(v, "XX")` is a programming error. Returning `false` hides the bug and looks like an invalid IE |
| DEC-24 | `inspect` (`getInfo`, `getFormat`, `getState`) raises on invalid input; `lookup` returns none only for a well-formed absent key (C-SIG-6, C-NULL-1) | `getInfo` returns null for invalid input | Null would mean both "invalid" and "not found". Two kinds keep them apart |
| DEC-25 | `getFormat` returns a record `{ format: "mercosul" \| "legacy" }` | A bare string | All `inspect` ops return records, so they can grow fields without a breaking change |
| DEC-26 | `generate` takes `uf` as an option (C-SIG-9 exception); other UF-dependent functions take it as an argument | UF as an argument everywhere | Keeps every generator `(options?)`; the CLI and MCP `generate` tool stay uniform |

### Names

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-7 | Acronyms are ordinary words in every language: `Cnpj`, `NfeKey`, `Cid10` (C-NAME-2) | Idiomatic initialisms (`CNPJ` in Go/C#, `NFeKey`) | Mechanical names: the naming tool can check every symbol without an exception list. Go lint accepts it in package-qualified names |
| DEC-8 | Go options are functional options (`cpf.IsValid(v, cpf.WithMode(cpf.ModeStrict))`) | `Options` struct (design §2) | `cpf.IsValid(v)` stays the common call, and adding an option never changes a signature |
| DEC-27 | Elixir returns `{:ok, v} \| {:error, e}` plus a raising `name!` twin; predicates return booleans | Only `{:error, reason}` (design §2) | The standard Elixir pair (`File.read`/`File.read!`). Design named the error shape only |
| DEC-28 | Java returns `Optional<T>` for "no result" and never `null` | Nullable returns with `@Nullable` | Matches design §2 and NullAway; one rule for all Java APIs |

### Errors

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-9 | One error type per package and language, with a closed `kind` enum (5 offline, 6 network kinds) plus `function`, `message`, optional `rule` and `field`. Messages are English and not tested (C-ERR-1..4) | A class per kind; localised PT-BR messages | 11 classes × 10 languages is a lot of surface, and Go and Rust use one type with a kind anyway. Tests compare kinds, never text. The docs explain each kind in PT-BR |
| DEC-29 | `apis` errors use a sibling type, so catching offline errors never swallows network errors | One error type for both packages | Packages version independently; mixing kinds would couple them |

### Normalisation

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-10 | Identifiers are strings only; numbers are invalid in dynamic languages (C-NORM-1) | Accept integers and left-pad | `int` drops leading zeros and cannot hold CNPJ letters. Padding guesses the length |
| DEC-11 | Strip only the domain's declared separators plus space (C-NORM-3) | Strip every non-alphanumeric (v1, brazilian-utils); or match the mask positions exactly | "Strip all" accepts `"52998224725abc"`-style garbage and hides data errors. Exact mask matching rejects common pasted forms like `529982247-25` |
| DEC-12 | Only ASCII digits; no NFKC folding (C-NORM-4) | NFKC (fullwidth `５` becomes `5`) | No Brazilian input method produces non-ASCII digits. NFKC needs Unicode tables in every runtime and the Lean model. Rejecting is simple and testable |
| DEC-13 | Case as the source writes it; lower-case invalid in upper-case domains (C-NORM-5) | Upper-case every letter first | D13. See section 1 |
| DEC-30 | UF arguments are case-insensitive (C-NORM-9), unlike identifier letters | Same strictness as DEC-13 | A UF is a parameter, not data being validated |
| DEC-31 | Inputs over 256 characters are rejected before any work (C-NORM-8) | No cap | Bounds CLI, MCP and fuzz cost. No Brazilian identifier is close to 256 |
| DEC-32 | `+` is never a separator; a domain that accepts `+55` states it as a rule (C-NORM-3, `phone.R9`) | `+` as a phone separator | Found by the phone doc: with `+` as a separator, `+1 (2)99999-9999` reads as DDD 12 + a valid mobile |

### Modes, provenance, versioning, docs

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-14 | Async only where the platform is async (TS, Dart, C#); sync elsewhere, Go takes `context.Context` (C-NET-1) | Async everywhere; or sync everywhere | Each package follows its ecosystem. A Python user does not want `asyncio` for a CEP lookup |
| DEC-15 | Law-driven rule changes are minor spec versions (C-VER-2) | Major for any behaviour change | Tracking the law is the product. The changelog names the act and the date |
| DEC-16 | PT-BR is the normative text; EN must match (C-DOC-1) | EN normative | Every source is in Portuguese and the default docs language is PT-BR (design #12) |
| DEC-17 | Business day = not Saturday, Sunday or a holiday in the requested scope | Banking business days (Res. CMN 4.880/2020) | The CMN rule is unread (sources-1, row 062). A `calendar: "banking"` option can come later |
| DEC-18 | `phone.isValid` always checks the 67 DDDs | A `mode` on phone too | See section 1 |
| DEC-33 | Function provenance = weakest **normative** rule; `convention` rules (normalisation, product choices) do not lower it (C-PROV-1) | Conventions count as `none` and lower the label | Otherwise every function would be labelled by our own normalisation choices |
| DEC-34 | Case source kinds: `official`, `secondary`, `derived`, `model`, `convention` (C-PROV-3) | Design §2's `official`, `rule`, `model`, `convention` | D0 calls hand-computed vectors "derived". `secondary` separates "printed in the deep research or a real published number" from "we computed it" |

### Interface format

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-35 | Check digits are described by a generic `weighted-sum` descriptor with an explicit `map` and **no default**; lint fails on any unmapped reachable value (§4.1) | Weights plus an implicit "10, 11 → 0" | The v1 RO bug came from a default map. The six examples in `interface/examples/` (CPF, CNPJ alphanumeric, voter ID with modes, RO IE, RENAVAM, boleto DAC) cover every remainder map Phase 1 found; `spec/tools/descriptor.py` runs 28 cases over them |
| DEC-36 | Modes live inside the map (`{ "strict": "1", "permissive": ["0","1"] }`); generators use the strict entry | Separate descriptors per mode | One descriptor per rule, and `strict ⊆ permissive` holds by construction |
| DEC-37 | Rules that do not fit get `custom` with a Lean name, not a bigger DSL (§4.3) | Grow the descriptor language until CNH, CAEPF and AP IE fit | Design §2 already rejected a logic DSL. Lean is the executable meaning; three customs with one shape trigger a new descriptor type |
| DEC-38 | Descriptor parity: `oracle describe` must equal the contract descriptors in CI (§7) | Trust the Lean author to match the JSON | Two encodings of one rule drift unless a machine compares them |
| DEC-39 | Cases live in `contract.json`; `spec/cases/<d>.json` is generated (contract + oracle model cases) and committed | Hand-written case files | One place to edit; generated files are checked by `check-generated` |

### From the behaviour docs

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-20 | `cpf.getInfo` returns regions 5-8 (BA/SE, MG, ES/RJ, SP) marked unconfirmed in the docs | Return only digits whose mapping a source states | The deep research lists only 0-4 and 9. The 5-8 mapping is widely known but unsourced; your call |
| DEC-40 | `legalProcess.isValid` checks the mod-97 check digits only, not J, TR or OOOO | Also check segment and court codes | The reports state only the mod-97 test; the TR order in the report has a SE/SP swap. Note: the literal test also accepts DD `00`, `01`, `99`, which generation never produces |
| DEC-41 | `pis.isValid` rejects only `00000000000` (D11). It is the only all-same value that passes the arithmetic, so "all-zero" and "all-same" give the same result | Copy the CPF all-same wording | Found by the PIS doc: s = 49d, so only d = 0 passes |
| DEC-42 | `renavam.isValid` accepts 9-digit input by left-padding with `00` (source-defined padding, C-NORM-7) | 11 digits only | The report reads Portaria DENATRAN 27/2013 as defining the padding. Only domain that pads |
| DEC-43 | CNH and voter ID have no display mask; `format` is unspecified until a source gives one | Invent `000000000-00` style masks | No report states one |
| DEC-44 | `cnpj.generate` draws positions 1-12 from `0-9A-Z` | Digits only | Tests should exercise the alphanumeric path. Digits-only is still reachable through `formatted`/options later |
| DEC-45 | `municipality.getCodeByName` matches names ignoring case, accents and extra spaces, requires the UF, returns the 7-digit code as a string or none | Exact match | No source defines matching. Exact match fails on `Sao Paulo` vs `São Paulo` |
| DEC-46 | `email.isValid` follows WHATWG "valid e-mail address", ASCII only, no length limits beyond the 256 cap | RFC 5322 | D9. WHATWG is what browsers enforce; RFC 5322 accepts forms nobody wants in a form field |
| DEC-47 | `boleto` canonical form is the 44-digit barcode. `isValid` accepts barcode or linha digitável (47/48 digits, all field DVs checked); `parse` and `format` take the barcode only (later phase) | `parse` converts an LD to the barcode | Found by the boleto doc: an LD with a wrong field DV would parse to a valid barcode and break the C-SIG-3 round trip. Conversion can be its own op later |
| DEC-48 | `date.isHoliday` state rows backed only by `dr-partc` ship as `consensus` and answer `true`. Rows where a text we read contradicts the report (PE 06/03, CE 25/03, AM 08/12) raise `unsupported` for that date | `unsupported` for every unconfirmed row | D6 already lists the UFs on hold. Holding every unconfirmed row would put BA, CE, MG, PA, PE and more on hold without a D-decision |
| DEC-49 | `date` functions are `consensus` in the catalog, not `official` | Keep `official` for the national scope | C-PROV-1: the function takes the weakest normative rule, and with `uf` it answers from `consensus` rows (and Good Friday, D6) |
| DEC-50 | A typed non-identifier argument that is not valid (a date that does not exist, an unknown UF) raises `invalid_argument`, not `invalid_input` | `invalid_input` | C-ERR keeps `invalid_input` for the identifier being checked; the date and UF are arguments |

## 3. D-decisions I had to interpret

| D | Reading used | Check |
|---|---|---|
| D5 | `rg.isValid` for other UFs is format-only; asking for a check digit raises `unsupported` | Fine? |
| D6 | State holidays for ES, MS, RN, RS, RR, SE, TO raise `unsupported`, also in the business-day functions | Fine? |
| D8 | The six IE items are partial holds; strict mode raises `unsupported` where the current format is on hold (MT, MS 50, PA 75) | Fine? |
| D11 | Applied to PIS only. RENAVAM has no all-zero rule (the PIS doc asked) | Confirm |
| D13 | "Uppercase input only" read as reject, and extended to all upper-case domains (DEC-13) | Confirm |
| D18 | Default permissive for voter ID, VIN, Pix phone and dual-format IE; generators always strict | Confirm |

## 4. Source gaps (not decisions, but they block an `official` label)

| Gap | Affects | Next step |
|---|---|---|
| Receita text for the CPF algorithm and remainder map | `cpf.*` | Fetch from another network (summary §7 item 2) |
| Remainder 0 for CNPJ: the FAQ formula gives 11, not a digit; only r = 1 → 0 is shown by an example | `cnpj.*` | Ask Receita or read IN RFB 2.229/2024 |
| FAQ example `AA.345.678/0003-??`: `-29` (rules.md) vs `-86` (summary). The saved PDF has no text layer | `cnpj` vectors | Read the printed page |
| Res. 192/2006 (CNH weights) and the scope of Res. 886/2021 art. 4 §1 | `cnh.*` | Read |
| TSE Res. 23.659/2021 and 20.132/1998 (403) | `voterId.*` | Fetch from another network |
| Correios addressing guide body: CEP length and mask are unsourced | `cep.*` | Read the guide |
| CONCLA 2021 PDF: legal-nature code format and table | `legalNature.*` | Parse the PDF (data package) |
| IBGE DTB 2025 files not parsed | `municipality.*` | Parse |
| Anatel Res. 749/2022 (520 from our host) | `phone.*`, `areaCode.*` | Fetch; or check the 67 DDDs against `pgcn.zip` |
| Planalto holiday laws | `date.*` | Fetch from another network |
| WHATWG regex came through a summarising fetch | `email.isValid` | Character-by-character check before freeze |
