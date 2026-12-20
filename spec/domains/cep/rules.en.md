# CEP (`cep`)

> Provenance: **consensus** · Source status: **report** · Family: `territory` · Catalog: `cep.isValid`, `cep.format`, `cep.generate`, `cep.getAddressInfo`, `cep.getInfoByAddress` (this phase); `cep.parse`, `cep.getState` (later phase) · Status: ship (D2 on the network operations)
>
> The PT-BR text is normative (C-DOC-1). This file must carry the same rule ids.

## What it is

The CEP is the postal addressing code issued by Correios. We treat it as 8 digits, shown as `00000-000`. The report read only the title of the Correios addressing guide. So the length and the mask are not confirmed yet (R1, R6).

There is no existence check offline. No source we read gives a check digit. So `isValid` only checks the shape (R4, R5).

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `correios-guia-enderecamento` | Guia de Endereçamento (Correios addressing guide) | 1 | `R/sources-4.md` line 32 (URL no. 5); verdict at line 113 (§5, cep row) | report | Only the title was read. It does not say the ranges per UF or the mask. Do not use it to claim the length or the mask until the body is read. |
| `correios-tudo-sobre-cep` | Tudo sobre CEP, Correios (proposed) | 1 | `R/sources-4.md` line 59 (URL no. 32) | report | Title only. New id, not yet in `sources.json`. |
| `correios-busca-cep` | Busca CEP, Correios (proposed) | 1 | `R/sources-4.md` line 54 (URL no. 27) | report | Interactive lookup of ranges by UF and locality. No bulk list. Not usable as data. |
| `correios-manual-api-busca-cep` | Manual API Busca CEP, Correios (proposed) | 1 | `R/deep-research.txt` note 245 (lines 2227-2228) | report | Not read. Part E says the official API uses contract credentials. |
| `correios-edne-basica` | e-DNE Básica, Correios (proposed) | 1 | `R/deep-research.txt` Part E, table (lines 1547-1570), notes 246 and 247 | unconfirmed | The report says a free Basic version exists. The claim comes from secondary notes (a blog and a Reddit post), not from the Correios site. |
| `dr-parte` | Deep research, Part E | 2 | `R/deep-research.txt` lines 1389-1400 and 1540-1570; notes 243-249 (lines 2225-2240) | read | Limits and terms of ViaCEP, BrasilAPI and CepAberto. Does not fix the length or the mask. |
| `viacep` | ViaCEP | 2 | `R/apis.md` ViaCEP section (lines 109-116); probe at line 29 | read | No SLA. Path `/ws/{cep}/json/`. Address search needs at least 3 characters and returns at most 50 results (home page text, read by an agent). No "not found" case was read. |
| `brasilapi` | BrasilAPI | 2 | `R/apis.md` BrasilAPI section (lines 97-107); probe at line 30 | read | Community service, in beta. No rate limit number. The v1 handler returns 429 to a Go client. We probed CEP v2. Not a rule source (D2). |

What the sources do **not** settle: the length and the mask of the CEP (the guide body was not read), the ranges per UF (`data.cepRanges`), and any existence check. ViaCEP and BrasilAPI are not rule sources (`R/summary.md`, D2). Do not cite them for a rule.

Do not reuse: `correios-busca-cep` as a dataset (it is an interactive lookup); notes 28 and 29 of `sources-4.md` (a third-party gist and the BrasilAPI handler code, both secondary).

## Functions

| Id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `cep.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |
| `cep.format` | format | `(value: string) -> string` | none | `invalid_input` |
| `cep.generate` | generate | `(options?) -> string` | `formatted: bool = false` | `invalid_argument` (bad option only) |
| `cep.getAddressInfo` | network (`apis`) | `(cep: string, options?) -> Record \| none` | `provider: "viacep" \| "brasilapi"` (default to be decided, see Open points) | `invalid_input`; `network`, `timeout`, `rate_limited`, `upstream` (C-ERR-2) |
| `cep.getInfoByAddress` | network (`apis`) | `(uf: string, city: string, street: string, options?) -> Record[]` | none | `invalid_argument` (UF); `invalid_input` (city or street under 3 characters); `network`, `timeout`, `rate_limited`, `upstream` |
| `cep.parse` | parse | `(value: string) -> string` | none | behaviour doc: later phase |
| `cep.getState` | inspect | `(value: string) -> Record` | none | behaviour doc: later phase (needs `data.cepRanges`, not read) |

Network operations (C-NET-1): in TS and Dart they are async (`Promise`, `Future`). In Python, Java, PHP, Go, Ruby and Rust they are sync. In C# the name gets the `Async` suffix and returns `Task`. In Elixir it is a plain call. Each client takes `baseUrl`, `timeout` (10 s), `userAgent` and no key (C-NET-2).

## Normalisation

C-NORM-1 to C-NORM-8 apply. C-NORM-9 applies to the UF in `getInfoByAddress`.

- Separators (C-NORM-3): `.`, `-` and the ASCII space, at any position and in any number.
- Alphabet: ASCII digits `0`-`9`. No letters (C-NORM-4).
- Length: exactly 8, after normalisation (R1, not confirmed). No padding: `1310100` does not become `01310100` (C-NORM-7).
- Canonical form: 8 digits, `01310100`.
- Display mask: `00000-000` (R6, not confirmed).
- Network operations send the canonical form in the URL path. The probes in `apis.md` (lines 29 and 30) used `01310100` and got a 200.

## Rules

| Id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `cep.R1` | After normalisation the value has exactly 8 ASCII digits. Canonical form `01310100` | all | `correios-guia-enderecamento` (body not read); `apis.md` probes, lines 29-30 (8 digits, 200) | consensus | unconfirmed |
| `cep.R2` | The separators are `.`, `-` and the ASCII space, at any position and in any number. Any other character makes the value invalid | all | C-NORM-3 | convention | - |
| `cep.R3` | Only ASCII digits `0`-`9`. Letters, digits from other scripts and full-width digits are invalid | all | C-NORM-4 | convention | - |
| `cep.R4` | There is no existence check offline. No check digit was read. An 8-digit value that meets R1-R3 may not exist | isValid, getAddressInfo | `sources-4.md` line 113 (§5, cep: "Existence check ... no") | consensus | report |
| `cep.R5` | `isValid` returns `true` if and only if the value meets R1-R3. It never raises an error because of the value. A check against UF ranges only comes in after `data.cepRanges` is read | isValid | C-SIG-1, C-SIG-2, R4 | convention | - |
| `cep.R6` | `format` returns `00000-000` for a value that meets R1-R3. Any other value raises `invalid_input`. There is no partial mask | format | C-SIG-4. Mask: no source read | convention | unconfirmed |
| `cep.R7` | `generate` returns a value that meets R1-R3, in canonical form unless `formatted: true`. `isValid` returns `true` for it. The value is for testing only: it may be a CEP in use (C-SIG-5) | generate | C-SIG-5 | convention | - |
| `cep.R8` | `generate` picks a number inside a range of a known UF. This is not guaranteed today, because `data.cepRanges` was not read. Until then, the only guarantee is R7 | generate | catalog (note on `cep.generate`); `correios-guia-enderecamento` (ranges not read) | consensus | unconfirmed |
| `cep.R9` | `getAddressInfo` normalises the value (R1-R3) before any network call. An invalid value returns `invalid_input` with no network call | getAddressInfo | C-NORM-1 to C-NORM-8; C-NET-4 | convention | - |
| `cep.R10` | ViaCEP and BrasilAPI are optional providers. Neither is a rule source. A provider result does not prove a rule or an official existence | getAddressInfo, getInfoByAddress | D2 (`summary.md`); `apis.md` ViaCEP and BrasilAPI sections | consensus | read |
| `cep.R11` | If the provider finds nothing for a well-formed CEP, `getAddressInfo` returns `none`. A network error never becomes `none` | getAddressInfo | C-NULL-1; C-ERR-2 (cites ViaCEP `{"erro": true}` as an example) | convention | unconfirmed |
| `cep.R12` | Network errors use C-ERR-2: `network`, `timeout`, `rate_limited` (429, with `retryAfter` when given), `upstream` (5xx or a body outside the schema). `auth` does not apply, because neither provider asks for a key. Retries: at most 2, only on `network`, `timeout`, 502, 503 and 504, with backoff | getAddressInfo, getInfoByAddress | C-ERR-2; C-NET-3; `apis.md` (no auth on ViaCEP or BrasilAPI) | convention | - |
| `cep.R13` | `getInfoByAddress` takes the UF (C-NORM-9). City and street, after `trim`, must have at least 3 characters. If not, `invalid_input` | getInfoByAddress | `apis.md` ViaCEP ("minimum 3 characters", home page text); C-NORM-9 | consensus | read |
| `cep.R14` | `getInfoByAddress` returns at most 50 results. With no result it returns an empty list, not `none` (C-NULL-2) | getInfoByAddress | `apis.md` ViaCEP ("at most 50 results"); C-NULL-2 | consensus | read |
| `cep.R15` | The library does not sweep CEPs. Mass use goes against the terms: BrasilAPI bars crawling and exhaustive loops; ViaCEP can block access for an indefinite time | getAddressInfo, getInfoByAddress | `deep-research.txt` Part E, note 243; `apis.md` ViaCEP (home page text) | consensus | report |

No digit algorithm: there is no sum or remainder map to show.

## Edge cases

- `""` and `"   "`: `isValid` gives `false`. `format` raises `invalid_input` (R1, C-SIG-1).
- `"01310-100"`, `"01310100"`, `" 01310-100 "` and `"01310 100"`: all normalise to `01310100` and pass the shape (R2). Convention.
- `"01310/100"`: `/` is not a CEP separator. Invalid (R2). Convention.
- `"01310-10a"`: a letter. Invalid (R3). Convention.
- `"０１３１０１００"` (full-width digits): invalid (R3, C-NORM-4). Convention.
- `"1310100"` (7 digits): invalid (R1). No padding (C-NORM-7). Convention.
- `"013101000"` (9 digits): invalid (R1). Convention.
- A value over 256 characters: `isValid` gives `false`; the other functions raise `invalid_input` (C-NORM-8).
- `"00000000"`: meets R1-R3, so `isValid` gives `true`. This shows that `isValid` does not check existence (R4, R5). Convention.
- Leading zeros count: `"01310100"` and `"1310100"` are different values (C-NORM-1).
- `getInfoByAddress` with a city or street of 1 or 2 characters: `invalid_input` (R13). Convention (see Open points, item 9).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `01310-100` | isValid | true | R1-R3, R5 | convention | Shape. The same CEP is the probe at `apis.md` line 29 (only the 200 status was read) |
| `01310100` | format | `01310-100` | R6 | convention | Mask not confirmed (R6) |
| `1310100` | isValid | false | R1 | convention | C-NORM-7 |
| `1310100` | format | error `invalid_input` | R1 | convention | C-SIG-4 |
| `013101000` | isValid | false | R1 | convention | C-NORM-7 |
| `01310.10a` | isValid | false | R3 | convention | C-NORM-4 |
| `０１３１０１００` | isValid | false | R3 | convention | C-NORM-4 |
| `01310/100` | isValid | false | R2 | convention | C-NORM-3 |
| `00000000` | isValid | true | R5 | convention | Shows the limit: valid shape, existence not checked |
| `generate()` | generate | 8 digits; `isValid` true | R7 | model | Property (oracle) |
| `generate({formatted: true})` | generate | matches `^\d{5}-\d{3}$`; `isValid` true | R6, R7 | model | Property. Depends on R6 (not confirmed) |
| `getAddressInfo("1310100")` | getAddressInfo | error `invalid_input`, no network | R9 | convention | C-NORM-7 |
| `getInfoByAddress("XX", "Sao Paulo", "Paulista")` | getInfoByAddress | error `invalid_argument` | R13 | convention | C-NORM-9 |
| `getInfoByAddress("SP", "Sao", "Pa")` | getInfoByAddress | error `invalid_input` (street with 2 characters) | R13 | convention | 3-character rule (`apis.md`) |

Pending, no verified result: `getAddressInfo("01310100")` (the ViaCEP reply with the address) and `getInfoByAddress("SP", "Sao Paulo", "Paulista")` (the list). Neither was run, because the reply bodies are not in the reports. Run them before closing the doc.

## Open points

1. **Correios addressing guide body not read.** R1, R6 and R8 stay `unconfirmed` until it is read. This blocks the `official` label. Pietro: decide whether to read the guide now.
2. **Mask `00000-000` (R6) has no source.** `cep.format` stays `consensus` in the catalog, because a convention does not lower the label (C-PROV-1). Pietro: accept that, or wait for the guide.
3. **Ranges per UF (`data.cepRanges`, licence unknown).** Without the table, `generate` only guarantees R7 and `isValid` only checks the shape. `cep.getState` (later phase) depends on it. Pietro: decide whether the table goes in, and from which source (Correios ranges or e-DNE).
4. **Conflict with C-NULL-2 on `getInfoByAddress`.** The review brief asked for `none` with no result. The `network` kind allows `none`, but C-NULL-2 says lists return an empty list. This doc follows C-NULL-2 (R14). Pietro: confirm. The convention is not changed.
5. **`provider` on `getAddressInfo`.** Two questions. (a) What is the default? No source. Proposal: `viacep`, the endpoint probed with a 200 in `apis.md`. (b) Is `provider` an operation option (C-SIG-7) or a client setting (C-NET-2)? Proposal: an operation option. Pietro decides.
6. **`Record` fields of `getAddressInfo`.** No report lists the reply fields. The v1 code in the repo has a type with ten fields (`packages/sdks/src/core/via-cep/via-cep.types.ts`). That code is not a source. Fix the list with a real reply.
7. **ViaCEP "not found" reply not read.** C-ERR-2 cites `{"erro": true}`, but no report read that body or its HTTP status. The v1 client in the repo checks only the HTTP status and returns the JSON, without looking at `erro`. Test with a well-formed CEP that is not in use. Until then R11 stays `unconfirmed`.
8. **Reply when ViaCEP blocks mass use not read.** We do not know if ViaCEP answers 429, 403 or another code when it blocks a client. That decides whether it maps to `rate_limited` or `upstream`.
9. **Minimum 3 characters: per field or street only?** The home page says "minimum 3 characters" without naming the field. R13 applies it to both city and street. Pietro: confirm.
10. **e-DNE Básica.** The report says a free Basic version exists. The sources are secondary notes (246 and 247). Note 245 says the official API uses contract credentials. Pietro: decide whether `correios-edne-basica` goes into `sources.json`, and with which status. It stays `unconfirmed` for now.
11. **New source ids** (`correios-tudo-sobre-cep`, `correios-busca-cep`, `correios-manual-api-busca-cep`, `correios-edne-basica`) are not in `sources.json`. Only these four are proposed here. I did not edit the file.
12. **Later phase.** `cep.parse` and `cep.getState` have no rules in this doc. `cep.getState` depends on item 3.
13. **`cepAberto`** (`apis`, hold for v1.1, token) is not in this doc. See the catalog.
