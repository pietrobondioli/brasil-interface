# Contract decisions

Every choice the contract makes where a reasonable library could choose otherwise. Each entry gives the decision, the alternative it rejects and the reason. Where it lands: a rule id in `conventions/conventions.md` (C-…), a section of `interface/contract-format.md` (§…) or a behaviour doc.

A change to one is a spec change: update this file, the convention or doc that applies it, and the affected cases in the same change.

## Scope and catalog

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-1 | Behaviour docs come first for the core 40 plus every op of `cpf`, `cnpj`, `pis`, `cnh`, `voterId`, `renavam`. Each catalog function says whether its doc is `written` or `pending` (C-PROV-6) | Only `cpf.*` | The six share the weighted mod-11 check-digit family; documenting them together gives one tested description of that family |
| DEC-2 | `bankAccount.isValid`, `certidao.isValid` and `registroProfissional.isValid` are on hold | Ship as consensus from v1 or brazilian-utils code | No source states a rule. CNAB layouts are per bank, the CNJ matrícula check-digit text has not been found, and professional councils publish no check digit. Code from other libraries is not a source |
| DEC-3 | `cep.getAddressInfo`, `cep.getInfoByAddress` live in `apis` (`package: "apis"` in the catalog) | Keep them in `core` as brazilian-utils does | `core` is offline with zero runtime dependencies. Keeping the ids keeps a one-to-one map with brazilian-utils |
| DEC-21 | Standards bodies (ISO, GS1, ISBN International, WHATWG, EMVCo, FEBRABAN) are labelled `consensus`, not `official` | A third label `standard` | `official` means Brazilian government text (DEC-51). A third label adds a value every consumer must handle, for a distinction the source list already shows |
| DEC-22 | `licensePlate.convertToMercosul` ships as `consensus` (Res. CONTRAN 969/2022 Anexo II not read) | Hold until Anexo II is read | Consensus rules ship with a label (DEC-51). The 0→A … 9→J mapping is the same in every source we have |
| DEC-51 | Every function carries a provenance label: `official` (Brazilian law, decree, resolution, normative instruction, government manual, STF) or `consensus` (open-data libraries, acquirer and ERP documents, secondary guides). Consensus rules ship (C-PROV) | Ship official rules only | CNH, RENAVAM, voter ID and most IEs have no published official algorithm, yet every Brazilian system validates them. The label tells users how far to trust each answer |
| DEC-52 | The `apis` package covers IBGE localidades, BCB SGS, BCB PTAX and BCB Focus | A wider set (Transparência, DataJud, community APIs) | All four are official, need no key and allow CORS |
| DEC-53 | BrasilAPI and ViaCEP are optional providers only and are never cited for a rule | Default providers | Community services with no SLA; BrasilAPI's terms bar crawling and exhaustive loops. The official CEP source is the Correios e-DNE |
| DEC-54 | Portal da Transparência is out of `apis` 1.0. If added, it needs the user's own key and has no CPF or NIS lookup | Ship it with the rest | Its person and benefit endpoints expose data on named people, and it has tight rate limits |
| DEC-55 | DataJud is out | Ship a DataJud client | Its terms bar commercial use, redistribution of derived data and collection of personal data |
| DEC-69 | The catalog lists the whole v1.0 scope, and each item says whether its behaviour doc is `written` or `pending`. Pending items claim no signature, output shape or provenance (`unverified`). Only written functions may be implemented (C-PROV-6) | Drop everything without a doc from the catalog; or mark it `hold` | Scope stays visible in one place, and a code generator or agent can tell from one field what is safe to build. `hold` means "decided not to ship yet", which is a different fact |
| DEC-68 | Câmara, Senado, PNCP and CEP Aberto clients wait for `apis` 1.1; Correios `buscaCep` and the Pix DICT lookup are out | Ship them in 1.0 | 1.0 keeps to the four official keyless APIs (DEC-52). Correios needs a commercial contract and DICT is open to Pix participants only (mTLS) |
| DEC-60 | Functions with no official source ship as `consensus`, except the holds in DEC-2 | Hold every function without an official source | Same reason as DEC-51 |

## Signatures and kinds

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-4 | `format`/`parse` check shape only (C-SIG-2) | `format` requires a valid check digit | One function (`isValid`) answers validity. Forms often show a typed value formatted next to an "invalid" message. Round trips stay simple to state and prove |
| DEC-5 | No as-you-type partial formatting (C-SIG-4) | Progressive masking like brazilian-utils JS | A UI concern with no single right answer across 10 languages. Can be added later as `formatPartial` without breaking anything |
| DEC-6 | `generate` has no `seed` (C-SIG-5) | `seed` with a shared PRNG spec so every language returns the same value | A cross-language PRNG is a spec of its own. Generators are tested by properties (`satisfies isValid`) and the Lean theorem quantifies over all seeds |
| DEC-23 | Predicates never raise for the value, but do raise `invalid_argument` for a bad option or UF (C-SIG-1, C-ERR-1) | Return `false` for everything | `ie.isValid(v, "XX")` is a programming error. Returning `false` hides the bug and looks like an invalid IE |
| DEC-24 | `inspect` (`getInfo`, `getFormat`, `getState`) raises on invalid input; `lookup` returns none only for a well-formed absent key (C-SIG-6, C-NULL-1) | `getInfo` returns null for invalid input | Null would mean both "invalid" and "not found". Two kinds keep them apart |
| DEC-25 | `getFormat` returns a record `{ format: "mercosul" \| "legacy" }` | A bare string | All `inspect` ops return records, so they can grow fields without a breaking change |
| DEC-26 | `generate` takes `uf` as an option (C-SIG-9 exception); other UF-dependent functions take it as an argument | UF as an argument everywhere | Keeps every generator `(options?)`; the CLI and MCP `generate` tool stay uniform |
| DEC-50 | A typed non-identifier argument that is not valid (a date that does not exist, an unknown UF) raises `invalid_argument`, not `invalid_input` | `invalid_input` | `invalid_input` is kept for the identifier being checked; the date and UF are arguments |

## Names

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-7 | Acronyms are ordinary words in every language: `Cnpj`, `NfeKey`, `Cid10` (C-NAME-2) | Idiomatic initialisms (`CNPJ` in Go/C#, `NFeKey`) | Mechanical names: the naming tool can check every symbol without an exception list. Go lint accepts it in package-qualified names |
| DEC-8 | Go options are functional options (`cpf.IsValid(v, cpf.WithMode(cpf.ModeStrict))`) | An `Options` struct | `cpf.IsValid(v)` stays the common call, and adding an option never changes a signature |
| DEC-27 | Elixir returns `{:ok, v} \| {:error, e}` plus a raising `name!` twin; predicates return booleans | Only `{:error, reason}` | The standard Elixir pair (`File.read`/`File.read!`) |
| DEC-28 | Java returns `Optional<T>` for "no result" and never `null` | Nullable returns with `@Nullable` | Works with NullAway; one rule for all Java APIs |

## Errors

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-9 | One error type per package and language, with a closed `kind` enum (5 offline, 6 network kinds) plus `function`, `message`, optional `rule` and `field`. Messages are English and not tested (C-ERR-1..4) | A class per kind; localised PT-BR messages | 11 classes × 10 languages is a lot of surface, and Go and Rust use one type with a kind anyway. Tests compare kinds, never text. The docs explain each kind in PT-BR |
| DEC-29 | `apis` errors use a sibling type, so catching offline errors never swallows network errors | One error type for both packages | Packages version independently; mixing kinds would couple them |

## Normalisation

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-10 | Identifiers are strings only; numbers are invalid in dynamic languages (C-NORM-1) | Accept integers and left-pad | `int` drops leading zeros and cannot hold CNPJ letters. Padding guesses the length |
| DEC-11 | Strip only the domain's declared separators plus space (C-NORM-3) | Strip every non-alphanumeric (v1, brazilian-utils); or match the mask positions exactly | "Strip all" accepts `"52998224725abc"`-style garbage and hides data errors. Exact mask matching rejects common pasted forms like `529982247-25` |
| DEC-12 | Only ASCII digits; no NFKC folding (C-NORM-4) | NFKC (fullwidth `５` becomes `5`) | No Brazilian input method produces non-ASCII digits. NFKC needs Unicode tables in every runtime and the Lean model. Rejecting is simple and testable |
| DEC-13 | ASCII letters `a`-`z` are upper-cased as one global normalisation step in every domain whose canonical form uses upper-case letters (CNPJ, plate, VIN, passport, RG `X`, and the rest). Outputs are upper case (C-NORM-5) | Reject lower case as invalid | People type plates and CNPJs in lower case, and no source gives letter case any meaning. One global step keeps every domain the same and the model simple |
| DEC-30 | UF arguments are case-insensitive (C-NORM-9) | Exact upper case only | A UF is a parameter, and the same reasoning as DEC-13 applies |
| DEC-31 | Inputs over 256 characters are rejected before any work (C-NORM-8) | No cap | Bounds CLI, MCP and fuzz cost. No Brazilian identifier is close to 256 |
| DEC-32 | `+` is never a separator; a domain that accepts `+55` states it as a rule (C-NORM-3, `phone.R9`) | `+` as a phone separator | With `+` as a separator, `+1 (2)99999-9999` reads as DDD 12 + a valid mobile |

## Modes, provenance, versioning, docs

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-14 | Async only where the platform is async (TS, Dart, C#); sync elsewhere, Go takes `context.Context` (C-NET-1) | Async everywhere; or sync everywhere | Each package follows its ecosystem. A Python user does not want `asyncio` for a CEP lookup |
| DEC-15 | Law-driven rule changes are minor spec versions (C-VER-2) | Major for any behaviour change | Tracking the law is the product. The changelog names the act and the date |
| DEC-16 | PT-BR is the normative text; EN must match (C-DOC-1) | EN normative | Every source is in Portuguese and the primary audience reads PT-BR |
| DEC-17 | Business day = not Saturday, Sunday or a holiday in the requested scope | Banking business days (Res. CMN 4.880/2020) | The CMN text has not been read. A `calendar: "banking"` option can come later |
| DEC-18 | `phone.isValid` always checks the 67 DDDs (no `mode`); only Pix phone keys get the strict/permissive split (DEC-65) | A `mode` on phone too | A phone validator that accepts DDD 10 would surprise users. Pix keys are the one place a payment system defines its own syntax |
| DEC-33 | Function provenance = weakest **normative** rule; `convention` rules (normalisation, product choices) do not lower it. A rule is `official` only when its Tier 1 text was read (C-PROV-1) | Conventions count as `none` and lower the label; or `official` for any Tier 1 citation | Otherwise every function would be labelled by our own normalisation choices, and users would read "official" for law nobody here has read |
| DEC-34 | Case source kinds: `official`, `secondary`, `derived`, `model`, `convention` (C-PROV-3) | `official`, `rule`, `model`, `convention` | `derived` marks values we computed; `secondary` marks values printed in a secondary source or a real published number. A computed vector is never a source |
| DEC-65 | An explicit `mode` (`permissive` default, `strict` opt-in) on four divergences: voter ID SP/MG remainder 0, VIN position-9 check, Pix phone DDD, dual-format IEs (BA, PE, RN, TO, MT, SP rural). Generators always produce the strict form (C-MODE) | Strict by default; or no modes | Where only consensus supports the strict rule, strict by default would reject valid numbers issued today. Strict stays available for systems that need it |

## Interface format and testing

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-35 | Check digits are described by a generic `weighted-sum` descriptor with an explicit `map` and **no default**; lint fails on any unmapped reachable value (§4.1) | Weights plus an implicit "10, 11 → 0" | A default map caused a real bug in v1 (RO IE). The six examples in `interface/examples/` (CPF, CNPJ alphanumeric, voter ID with modes, RO IE, RENAVAM, boleto DAC) cover every remainder map in the sources; `spec/tools/descriptor.py` lints them and runs their cases |
| DEC-36 | Modes live inside the map (`{ "strict": "1", "permissive": ["0","1"] }`); generators use the strict entry | Separate descriptors per mode | One descriptor per rule. `strict ⊆ permissive` is checked by the descriptor lint |
| DEC-37 | Rules that do not fit get `custom` with a Lean name, not a bigger DSL (§4.3) | Grow the descriptor language until CNH, CAEPF and AP IE fit | A logic DSL would be a second programming language to specify and test. Lean is the executable meaning; three customs with one shape trigger a new descriptor type |
| DEC-38 | Descriptor parity: `oracle describe` must equal the contract descriptors in CI (§7) | Trust the Lean author to match the JSON | Two encodings of one rule drift unless a machine compares them |
| DEC-39 | Cases live in `contract.json`; `spec/cases/<d>.json` is generated (contract + oracle model cases) and committed | Hand-written case files | One place to edit; generated files are checked by `check-generated` |
| DEC-64 | Conformance runs against an independent oracle that generates fresh cases in CI, with permanent canaries (a lookup-table implementation, a hashed lookup, an edge-case bug) and the CNJ annex example `0000100-15.2008.4.03.0000` as a must-fail case (§7) | Committed vectors only | An implementation that memorises the committed vectors passes them. Only fresh cases catch it |

## Domain rules

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-19 | CPF all-same rejection (`111.111.111-11`) is a consensus **rule** (`cpf.R5`), encoded as its own predicate in Lean and the oracle | A convention | The secondary compilation (`dr-a1`) states it, so it is a rule with a source |
| DEC-20 | `cpf.getInfo` returns regions 5-8 (BA/SE, MG, ES/RJ, SP) marked unconfirmed in the docs | Return only digits whose mapping a source states | `dr-a1` lists only 0-4 and 9. The 5-8 mapping is widely used but unsourced |
| DEC-40 | `legalProcess.isValid` checks the mod-97 check digits only, not J, TR or OOOO | Also check segment and court codes | The sources state only the mod-97 test; the court table in `dr-a19` has an SE/SP swap. The literal test also accepts DD `00`, `01`, `99`, which generation never produces |
| DEC-41 | `pis.isValid` rejects only `00000000000`. It is the only all-same value that passes the arithmetic, so "all-zero" and "all-same" give the same result | Copy the CPF all-same wording | s = 49d, so only d = 0 passes |
| DEC-42 | `renavam.isValid` accepts 9-digit input by left-padding with `00` (source-defined padding, C-NORM-7) | 11 digits only | `dr-a9` reads Portaria DENATRAN 27/2013 as defining the padding. Only domain that pads |
| DEC-43 | CNH and voter ID have no display mask, so `cnh.format` and `voterId.format` are on hold and `generate` has no `formatted` option for them | Invent `000000000-00` style masks; or define `format` as returning the canonical form | No source states a mask. A `format` that returns the canonical form would be a second `parse` |
| DEC-44 | `cnpj.generate` draws positions 1-12 from `0-9A-Z` | Digits only | Tests should exercise the alphanumeric path. Digits-only can come later as an option |
| DEC-45 | `municipality.getCodeByName` matches names ignoring case, accents and extra spaces, requires the UF, returns the 7-digit code as a string or none | Exact match | No source defines matching. Exact match fails on `Sao Paulo` vs `São Paulo` |
| DEC-46 | `email.isValid` follows WHATWG "valid e-mail address", ASCII only, no length limits beyond the 256 cap | RFC 5322 | There is no government rule (DEC-60). WHATWG is what browsers enforce; RFC 5322 accepts forms nobody wants in a form field |
| DEC-47 | `boleto` canonical form is the 44-digit barcode. `isValid` accepts barcode or linha digitável (47/48 digits, all field DVs checked); `parse` and `format` take the barcode only | `parse` converts an LD to the barcode | An LD with a wrong field DV would parse to a valid barcode and break the C-SIG-3 round trip. Conversion can be its own op later |
| DEC-48 | `date.isHoliday` state rows backed only by `dr-partc` ship as `consensus` and answer `true`. Rows where a text we read contradicts it (PE 06/03, CE 25/03, AM 08/12) raise `unsupported` for that date | `unsupported` for every row not backed by a read text | Holding every such row would take BA, CE, MG, PA, PE and more off the table with no conflict to justify it. A known conflict is the only reason to refuse |
| DEC-49 | `date` functions are `consensus` in the catalog, not `official` | Keep `official` for the national scope | C-PROV-1: the function takes the weakest normative rule, and with `uf` it answers from `consensus` rows (and Good Friday, DEC-57) |
| DEC-56 | `rg.isValid` checks SP, RJ and MG check digits as `consensus`; other UFs are format only, and asking for a check digit there raises `unsupported` | Format only everywhere; or extend one algorithm to all UFs | Only those three UFs have a known rule. The CIN uses the CPF as its number (Decreto 10.977/2022) |
| DEC-57 | Holidays: national list (1/1, 21/4, 1/5, 7/9, 12/10, 2/11, 15/11, 20/11, 25/12, plus Good Friday). State rows ship by provenance. ES, MS, RN, RS, RR, SE and TO raise `unsupported` with a `uf`, also in the business-day functions, until their laws are read | Ship every state from the secondary compilation | For those seven the evidence conflicts or is incomplete (several candidate laws, an unclear act, a date not recovered). A wrong holiday silently shifts business-day results |
| DEC-58 | Municipal holidays are out | A municipal table | The holiday table covers federal and state scope. Lei 9.093/1995 art. 2 allows up to four municipal religious holidays per city, a separate dataset |
| DEC-59 | IE: the `dr-partb` table is the master, using the `ie-comparison` result where SINTEGRA and the compilation agree. Six items are partial holds; strict mode raises `unsupported` where the current format is on hold (MT, MS 50, PA 75). Rules that would reject numbers issued today (MA prefix 12, GO prefixes, AL type digits, TO type codes) are rules with their own provenance, not modes | SINTEGRA printouts as master | No state act was read in full for any UF, and the SINTEGRA pages are 2023 printouts, not acts. SP and PE are graded `consensus` |
| DEC-61 | CPF ships with its known detection limit: a single-digit change at positions 1 and 6 can go undetected (178,512,392 of 99 billion substitutions, 0.18%) | Claim every single-digit error is caught; or hold CPF until the Receita text is read | The algorithm is universal consensus. The Lean model (`lean-cpf-model`) proves the limit, so the docs state it |
| DEC-62 | PIS uses the SIPREV RV_03 algorithm (Dataprev) and rejects all-zero. RENAVAM has no all-zero rule | Accept all-zero, as the ANS code does | All-zero is not an issued number. The all-zero rule is a PIS choice and is not extended to domains whose sources do not state it |
| DEC-63 | CNH structure and check digit (with the discount step) ship as `consensus` | Structure only | Res. CONTRAN 1.020/2025 gives the structure; the weights come from `dr-a3`. The discount step explains why other libraries disagree on about 9% of numbers |
| DEC-66 | Data licences: the BCB bank list ships under ODbL with a notice; CID-11 is not bundled (CC BY-ND), CID-10 (DATASUS) is used; Registro.br RDAP is out (its terms bar redistribution and commercial use) | Bundle every table under the package licence | Each source's licence decides what the package may ship |
| DEC-67 | BCB SGS is read through REST; OData only after a live test | Move to OData now | The SOAP service ends 15/01/2027 and REST stays. The OData documentation could not be verified |

## Source gaps (they block an `official` label)

| Gap | Affects | Next step |
|---|---|---|
| Receita text for the CPF algorithm and remainder map | `cpf.*` | Read the Receita text |
| Remainder 0 for CNPJ: the FAQ formula gives 11, not a digit; only r = 1 → 0 is shown by an example | `cnpj.*` | Ask Receita or read IN RFB 2.229/2024 |
| FAQ example `AA.345.678/0003-??`: two readings disagree (`-29` vs `-86`); the saved PDF has no text layer. Our computation gives `-86` | `cnpj` cases | Read the printed page |
| Res. CONTRAN 192/2006 (CNH weights) and the scope of Res. 886/2021 art. 4 §1 | `cnh.*` | Read |
| TSE Res. 23.659/2021 and 20.132/1998 | `voterId.*` | Read |
| Correios addressing guide body: CEP length and mask are unsourced | `cep.*` | Read the guide |
| CONCLA 2021 PDF: legal-nature code format and table | `legalNature.*` | Parse the PDF (data package) |
| IBGE DTB 2025 files not parsed | `municipality.*` | Parse |
| Anatel Res. 749/2022 not read | `phone.*`, `areaCode.*` | Read; or check the 67 DDDs against `pgcn.zip` |
| Holiday laws on Planalto not read | `date.*` | Read |
| WHATWG regex not checked character by character | `email.isValid` | Check before freeze |
