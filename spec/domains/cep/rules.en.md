# CEP (`cep`)

> Catalog (generated, do not edit): family `territory` · `cep.format` (official, read), `cep.generate` (consensus, unconfirmed), `cep.getAddressInfo` (consensus, cited), `cep.getInfoByAddress` (consensus, cited), `cep.getState` (consensus, unconfirmed), `cep.isValid` (consensus, cited), `cep.parse` (official, read)
>
> The PT-BR text is normative (C-DOC-1). This file must carry the same rule ids.

## What it is

The CEP is the postal addressing code issued by Correios. We treat it as 8 digits, shown as `00000-000`. We read the body of the Correios addressing guide and the Tudo sobre CEP page. Both say the CEP has eight digits, and the guide shows the example `01311-000` (R1, R6). The guide does not define the mask in words: it comes only from the example.

There is no existence check offline. The CEP has no check digit of its own. The guide shows a "Validador do CEP Destino" (destination validator), a digit computed from the 8 digits and printed on the label. It does not validate the CEP (R4). So `isValid` only checks the shape (R4, R5).

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `correios-guia-enderecamento` | Guia de Endereçamento (Correios addressing guide) | 1 | CEP definition; example `01311-000` | read | Body read: "conjunto numérico de oito dígitos" (R1) and the example (R6). It has no ranges per UF and no mask in words. The "Validador do CEP Destino" is a label field, not a digit of the CEP (R4). |
| `correios-tudo-sobre-cep` | Tudo sobre CEP, Correios | 1 | CEP definition | read | "constituído de oito algarismos" (R1). |
| `correios-busca-cep` | Busca CEP, Correios | 1 | Lookup page; Sobre page (`veja_tambem/sobre`), usage notice | read | The range search needs a CAPTCHA and its results are not archived. Sobre notice (archived `correios-busca-cep-sobre.txt`): "O uso deste aplicativo é restrito a consultas individuais de CEP, destinadas a endereçamentos de objetos de correspondências a serem postadas nos Correios. Para outras finalidades consulte o e-DNE." Not usable as data. |
| `correios-manual-api-busca-cep` | Manual API Busca CEP, Correios | 1 | Sections 1.2 and 1.3; `GET /v1/ufs` | read | Archived. Section 1.2: the API "tem o escopo exclusivo de consulta aos dados de endereçamento pelos clientes detentores de contratos comerciais". Section 1.3 needs a commercial contract with service code 86738. `GET /v1/ufs` "Lista todas as UFs e suas respectivas faixas de CEP". The manual states no use limit on the returned data. The API is not free. |
| `correios-edne-basica` | e-DNE, Correios (product page and price table) | 1 | Product page: "Produto licenciado"; "Informações legais"; price table | read | A licensed product with use limits. Basic (R$ 2.950,00) and Master (R$ 6.950,00) are paid in the price table. Free use (e-DNE-GU) is only for the company's own addresses and Correios postings. The page does not mention the UF range table. The free Basic claim in `dr-parte` (notes 246 and 247) is not supported (R17). |
| `cep-go-xutils` | go-xutils, `cep_const.go` (MIT) | 2 | State rows (empty city) | read | Embeds the tamnil gist CSV byte for byte. Not independent. Comparison only (DEC-151), not a basis of the table. |
| `cep-brazilian-utils` | brazilian-utils, `CEP_RANGES` (MIT) | 2 | `cep-ranges.ts` | read | Based on the tamnil gist (its header). Not independent. Comparison only (DEC-151), not a basis of the table. |
| `cep-massa-br` | massa-br, UFS table (MIT, test data generator) | 2 | `index.js` | read | Omits the second range of AM, DF and GO; RR ends at 69389999. Comparison only (DEC-151), not a basis of the table. |
| `cep-kennyaires` | faixas-de-cep-cidades-do-brasil (MIT) | 2 | City rows | read | City rows. Comparison only (DEC-151), not a basis of the table. |
| `cep-tamnil-gist` | tamnil gist, `ceps.csv` | 2 | Origin of the lists above | read | No licence stated. Not bundled. Comparison only (DEC-151), not a basis of the table. |
| `receita-cnpj-estabelecimentos` | Receita Federal, CNPJ open data: Estabelecimentos (CEP and UF per establishment) | 2 | `Estabelecimentos1.zip`, folder 2026-12, fields 19 and 20 | read | Totals per block and state in `spec/evidence/cep-receita/`. The basis of the table. Licence not confirmed (R17). |
| `cnes-base-dados` | DATASUS, CNES base de dados (health establishments) | 2 | `tbEstabelecimento202611.csv`: `CO_CEP`; UF from the first two digits of `CO_UNIDADE` | read | Second source. Confirms every settled range and contradicts none. Totals in `spec/evidence/cep-receita/`. Licence not found (R17). |
| `receita-dados-publicos-cnpj` | Receita Federal, Dados Públicos CNPJ page (archived) | 2 | Page footer | read | Says the site content is CC BY-ND 3.0. It does not state the licence of the dataset files. |
| `cep-crosscheck-sites` | Official tribunal and government site pages, one CEP per state | 1 | `spec/evidence/cep-lists/crosscheck.json` | cited | Search results only, not archived. DF and RJ use archived documents (`stf-adi-3940`, `obmep-cpf`). Each CEP lands in its state's settled range (R19). |
| `dr-parte` | Secondary research compilation (Dec 2026), Part E public APIs | 2 | Part E, notes 243-249 | read | Limits and terms of ViaCEP, BrasilAPI and CepAberto. Does not fix the length or the mask. |
| `viacep` | ViaCEP | 2 | Home page; replies recorded in `spec/domains/cep/fixtures` (2026-12-22) | read | No SLA. Path `/ws/{cep}/json/`. Address search needs at least 3 characters and returns at most 50 results (home page text, confirmed by the probes). Unknown CEP: 200 with `{"erro": "true"}` (R26). Not a rule source (DEC-53). |
| `brasilapi` | BrasilAPI | 2 | CEP v2, replies recorded in `spec/domains/cep/fixtures` (2026-12-22) | read | Community service, in beta. No rate limit number. A 404 mixes "does not exist" and "service down" (R27). Not a rule source (DEC-53). |

What the sources do **not** settle: the licence of the two datasets (`data.cepRanges`, R17), the 31 unsupported runs (R20), and any existence check. The length and the mask are settled (R1, R6), but the mask comes only from the guide's example. ViaCEP and BrasilAPI are not rule sources (DEC-53). Do not cite them for a rule.

Do not reuse: `correios-busca-cep` as a dataset (it is an interactive lookup), or the third-party gist and the BrasilAPI handler code (both secondary). The MIT lists are a comparison only, never a basis (DEC-151).

## Functions

| Id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `cep.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |
| `cep.format` | format | `(value: string) -> string` | none | `invalid_input` |
| `cep.generate` | generate | `(options?) -> string` | `formatted: bool = false` | `invalid_argument` (bad option only) |
| `cep.getAddressInfo` | network (`apis`) | `(cep: string, options?) -> CepAddress \| none` | `provider: "viaCep" \| "brasilApi"` (default `viaCep`, R23); client options (`baseUrl`, `timeout`, `userAgent`) | `invalid_argument` (provider, options); `invalid_input` (CEP); `network`, `timeout`, `rate_limited`, `upstream`, `not_found` (C-ERR-2) |
| `cep.getInfoByAddress` | network (`apis`) | `(uf: string, city: string, street: string, options?) -> list<CepAddress>` | client options (`baseUrl`, `timeout`, `userAgent`) | `invalid_argument` (UF, options); `invalid_input` (city or street under 3 characters); `network`, `timeout`, `rate_limited`, `upstream` |
| `cep.parse` | parse | `(value: string) -> string` | none | `invalid_input` (R16) |
| `cep.getState` | inspect | `(value: string) -> Record` (`{ uf }`) | none | `invalid_input` (shape, R18); `unsupported` (unsupported range, R20); `out_of_range` (`00000000` to `00999999`, R21) |

Network operations (C-NET-1): in TS and Dart they are async (`Promise`, `Future`). In Python, Java, PHP, Go, Ruby and Rust they are sync. In C# the name gets the `Async` suffix and returns `Task`. In Elixir it is a plain call. Each client takes `baseUrl`, `timeout` (10 s), `userAgent` and no key (C-NET-2).

## Normalisation

C-NORM-1 to C-NORM-8 apply. C-NORM-9 applies to the UF in `getInfoByAddress`.

- Separators (C-NORM-3): `.`, `-` and the ASCII space, at any position and in any number.
- Alphabet: ASCII digits `0`-`9`. No letters (C-NORM-4).
- Length: exactly 8, after normalisation (R1, confirmed by the guide). No padding: `1310100` does not become `01310100` (C-NORM-7).
- Canonical form: 8 digits, `01310100`.
- Display mask: `00000-000` (R6, shown in the guide's example).
- Network operations send the canonical form in the URL path. The ViaCEP and BrasilAPI probes used `01310100` and got a 200.

## Rules

| Id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `cep.R1` | After normalisation the value has exactly 8 ASCII digits. Canonical form `01310100` | all, parse | `correios-guia-enderecamento` (CEP definition: "conjunto numérico de oito dígitos"); `correios-tudo-sobre-cep` (CEP definition: "oito algarismos") | official | read |
| `cep.R2` | The separators are `.`, `-` and the ASCII space, at any position and in any number. Any other character makes the value invalid | all | C-NORM-3 | convention | - |
| `cep.R3` | Only ASCII digits `0`-`9`. An ASCII letter is invalid by this rule. A digit from another script or a full-width digit is a symbol, invalid by R2 (C-NORM-4) | all | C-NORM-4 | convention | - |
| `cep.R4` | There is no existence check offline. The CEP has no check digit of its own. The guide shows a "Validador do CEP Destino" of 1 digit, computed from the 8 digits, but it is a label field and does not validate the CEP. An 8-digit value that meets R1-R3 may not exist | isValid, getAddressInfo | `correios-guia-enderecamento` (body read: "Validador do CEP Destino", a field of the label data line, not a digit of the CEP); no source gives a bulk CEP dataset (Busca CEP, Lei 6.538/1978) | consensus | cited |
| `cep.R5` | `isValid` returns `true` if and only if the value meets R1-R3. It never raises an error because of the value. It does not check the UF ranges of `data.cepRanges`: `cep.getState` does (R19) | isValid | C-SIG-1, C-SIG-2, R4 | convention | - |
| `cep.R6` | `format` returns `00000-000` for a value that meets R1-R3. Any other value raises `invalid_input`. There is no partial mask | format | `correios-guia-enderecamento` (example `01311-000`, CEP definition: the mask comes from the example; the guide does not define it in words). Error and "no partial mask": C-SIG-4 (convention) | official | read |
| `cep.R7` | `generate` returns a value that meets R1-R3, in canonical form unless `formatted: true`. `isValid` returns `true` for it. The value is for testing only: it may be a CEP in use (C-SIG-5) | generate | C-SIG-5 | convention | - |
| `cep.R8` | `generate` picks a number inside a range of a known UF. This is not guaranteed: `generate` does not draw from `data.cepRanges` (DEC-153). The only guarantee is R7 | generate | catalog (note on `cep.generate`); `correios-guia-enderecamento` (body read: no ranges per UF) | consensus | unconfirmed |
| `cep.R9` | `getAddressInfo` first counts the raw value: more than 256 code points, before `trim`, returns `invalid_input` with no network call (C-NORM-8). Then it normalises the value (R1-R3). An invalid value returns `invalid_input` with no network call | getAddressInfo | C-NORM-1 to C-NORM-8; C-NET-4 | convention | - |
| `cep.R10` | ViaCEP and BrasilAPI are optional providers. Neither is a rule source. A provider result does not prove a rule or an official existence | getAddressInfo, getInfoByAddress | DEC-53; ViaCEP and BrasilAPI service pages | consensus | read |
| `cep.R11` | If the provider finds nothing for a well-formed CEP, `getAddressInfo` returns `none` (R26 for ViaCEP, R27 for BrasilAPI). A network error never becomes `none` | getAddressInfo | C-NULL-1; C-ERR-2 | convention | - |
| `cep.R12` | Network errors use C-ERR-2: `network`, `timeout`, `rate_limited` (429, with `retryAfter` when given), `upstream` (5xx; a 400 from either provider, because the value was already checked before the call (R9); any other status with no kind of its own; or a body outside the schema) and `not_found` (404 from the provider, when the function does not give `none`). `auth` does not apply, because neither provider asks for a key. Retries: at most 2, only on `network`, `timeout`, 502, 503 and 504, with backoff | getAddressInfo, getInfoByAddress | C-ERR-2; C-NET-3; ViaCEP and BrasilAPI (no auth) | convention | - |
| `cep.R13` | `getInfoByAddress` takes the UF (C-NORM-9). City and street, after `trim`, must have at least 3 characters. If not, `invalid_input`. The rule holds for both fields: the probes with city `Sa` and with street `Pa` gave 400. A city or street that is not valid text (a lone surrogate, or bytes that are not UTF-8) is `invalid_input` too, before any request (C-NORM-1) | getInfoByAddress | C-NORM-9; ViaCEP probes (400 with 2 characters) | convention | - |
| `cep.R14` | `getInfoByAddress` returns at most 50 results: the provider caps the list at 50 (the search for `Paulista` returned 50). With no result it returns an empty list, not `none` (C-NULL-2) | getInfoByAddress | C-NULL-2; ViaCEP probe | convention | - |
| `cep.R15` | The library does not sweep CEPs. Mass use goes against the terms: BrasilAPI bars crawling and exhaustive loops; ViaCEP can block access for an indefinite time | getAddressInfo, getInfoByAddress | `dr-parte`, note 243; ViaCEP home page | consensus | cited |
| `cep.R16` | `parse` returns the canonical form `01310100` for a value that meets R1-R3. Any other value raises `invalid_input`. `parse` adds no mask and does not check existence (R4) | parse | R1-R3; C-NORM-1 to C-NORM-8 | convention | - |
| `cep.R17` | Owner decision, DEC-135 (2026-12-22): `cep.getState` ships in 1.0.0. Pietro accepted the licence risk on 2026-12-22 to ship the CEP ranges as public facts. The ranges come from open data of the Receita Federal (CNPJ) and DATASUS (CNES) (DEC-151). No licence is confirmed. The Receita page footer reads: "Todo o conteúdo deste site está publicado sob a licença Creative Commons Atribuição-SemDerivações 3.0 Não Adaptada" (CC BY-ND 3.0, for the site). The dataset page did not render, so the licence of the CNPJ files was not read. No licence text was found for CNES. Both are credited in `NOTICE`. This is not settled law (DEC-135) | getState, data.cepRanges | Owner decision (DEC-135), not an official rule. Basis: `receita-cnpj-estabelecimentos`, `cnes-base-dados`, `receita-dados-publicos-cnpj` | consensus | unconfirmed |
| `cep.R18` | `getState` normalises the value (R1-R3). A value that fails them raises `invalid_input` (C-SIG-6) | getState | R1-R3; C-SIG-6 | convention | - |
| `cep.R19` | A CEP in a settled range of `data.cepRanges` (32 ranges for the 27 states, DEC-151) returns the record `{ uf }` of the state that owns the range. Only the block is checked: the CEP need not be in use (R4) | getState | DEC-151; `receita-cnpj-estabelecimentos` (dominant state of each block: at least 5 rows and 95%, our choice); `cnes-base-dados` (no contradicting state) | consensus | read |
| `cep.R20` | A CEP in an unsettled range (31 ranges in `data.cepRanges`: block edges, borders between two states, blocks with too few rows, and the 158 blocks whose state moves with the threshold) raises `unsupported`: the table has no state for it, on purpose | getState | DEC-151, DEC-152; C-ERR-1 | convention | - |
| `cep.R21` | A CEP in `00000000` to `00999999` raises `out_of_range`. The table covers `01000000` to `99999999` with no gap | getState | DEC-152; C-ERR-1 | convention | - |
| `cep.R22` | The rows of `data.cepRanges` cover `01000000` to `99999999` with no gap or overlap. Each settled row has one state. The rows are the output of the derivation in DEC-151. `scripts/test_cep_ranges.py` checks this, the CNES agreement and the 158-block count | getState, data.cepRanges | DEC-151 | convention | - |
| `cep.R23` | `getAddressInfo` has the option `provider`: `viaCep` (default) or `brasilApi`. Any other value raises `invalid_argument` (field `provider`) before any request (C-OPT-2). The default base depends on the provider: `https://viacep.com.br` for `viaCep` and `https://brasilapi.com.br` for `brasilApi`. A `baseUrl` given applies to the chosen provider (C-NET-2). | getAddressInfo | C-OPT-2; C-NET-2; DEC-158 | convention | - |
| `cep.R24` | The `CepAddress` record has only the fields both providers give: `cep` (8 digits, no hyphen), `uf`, `city`, `neighborhood` and `street`. An empty field from the provider becomes empty text. Complement, IBGE code, DDD and coordinates are left out (DEC-159). | getAddressInfo, getInfoByAddress | DEC-159; respostas gravadas do ViaCEP e do BrasilAPI | convention | - |
| `cep.R25` | Reply mapping. ViaCEP: `cep` (`01001-000`, hyphen removed), `uf` goes to `uf`, `localidade` goes to `city`, `bairro` goes to `neighborhood` and `logradouro` goes to `street`. BrasilAPI (`/api/cep/v2/{cep}`): `state` goes to `uf`; `cep`, `city`, `neighborhood` and `street` as they are. A body without these fields, or a `cep` without 8 digits, is `upstream`. | getAddressInfo, getInfoByAddress | respostas gravadas viacep-01001000 e brasilapi-cep-01001000 | convention | - |
| `cep.R26` | With `provider: viaCep`, a well-formed CEP that ViaCEP does not have answers 200 with `{"erro": "true"}` (text, as recorded; a boolean `true` counts too). `getAddressInfo` gives `none` (C-NULL-1). This is the only not-found reply of ViaCEP that the library handles. | getAddressInfo | resposta gravada viacep-99999999-inexistente | convention | - |
| `cep.R27` | With `provider: brasilApi`, a 404 reply gives `none`. BrasilAPI uses the same 404 when no service finds the CEP and when a service does not answer: the body lists the errors per service and does not tell the two cases apart. The library does not tell them apart either, so this case is a limit of the provider (DEC-160). For an exact answer, use `viaCep`. | getAddressInfo | resposta gravada brasilapi-cep-inexistente (404, service_error); DEC-160 | convention | - |
| `cep.R28` | `getInfoByAddress` makes a GET to `{baseUrl}/ws/{UF}/{city}/{street}/json/`, with the UF in upper case and the city and the street percent-encoded in UTF-8. The reply is a list of up to 50 items (R14), and each item becomes `CepAddress` (R24, R25). The list keeps the order of ViaCEP and is not sorted again. An empty list stays empty. | getInfoByAddress | respostas gravadas viacep-busca-sp-sao-paulo-paulista (50 itens) e viacep-busca-vazia | convention | - |

No digit algorithm: there is no sum or remainder map to show.

## Edge cases

- `""` and `"   "`: `isValid` gives `false`. `format` raises `invalid_input` (R1, C-SIG-1).
- `"01310-100"`, `"01310100"`, `" 01310-100 "` and `"01310 100"`: all normalise to `01310100` and pass the shape (R2). Convention.
- `"01310/100"`: `/` is not a CEP separator. Invalid (R2). Convention.
- `"01310-10a"`: a letter. Invalid (R3). Convention.
- `"０１３１０１００"` (full-width digits): invalid (R3, C-NORM-4). Convention.
- `"1310100"` (7 digits): invalid (R1). No padding (C-NORM-7). Convention.
- `"013101000"` (9 digits): invalid (R1). Convention.
- A value over 256 code points, counted before `trim`: `isValid` gives `false`; the other functions raise `invalid_input` (C-NORM-8).
- `"00000000"`: meets R1-R3, so `isValid` gives `true`. This shows that `isValid` does not check existence (R4, R5). Convention.
- Leading zeros count: `"01310100"` and `"1310100"` are different values (C-NORM-1).
- `getInfoByAddress` with a city or street of 1 or 2 characters: `invalid_input` (R13). Convention (see Open points, item 9).
- `getAddressInfo("99999999")` with ViaCEP: `none` (R26). With BrasilAPI: `none` from the 404, with the limit of R27.
- `"01311-000"` (SP): `getState` returns `{ uf: "SP" }` (R19).
- `"69300-000"` (block between AM and RR, unsettled): `getState` raises `unsupported` (R20).
- `"00500-000"` (no block): `getState` raises `out_of_range` (R21).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `"01311-000"` | getState | `{ uf: "SP" }` | R19 | secondary | `correios-guia-enderecamento` (example `01311-000`) |
| `"69300-000"` | getState | error `unsupported` | R20 | convention | DEC-151 |
| `"78900-000"` | getState | `{ uf: "RO" }` | R19 | consensus | `receita-cnpj-estabelecimentos`, `cnes-base-dados` |
| `"1310100"` | getState | error `invalid_input` | R18 | convention | C-SIG-6 |
| `01311-000` | isValid | true | R1, R2, R5 | official | Example printed in the Correios addressing guide |
| `01310-100` | isValid | true | R1-R3, R5 | convention | Shape. The same CEP is the ViaCEP probe (only the 200 status was read) |
| `01310100` | format | `01310-100` | R6 | convention | Mask from the guide's example (R6) |
| `1310100` | isValid | false | R1 | convention | C-NORM-7 |
| `1310100` | format | error `invalid_input` | R1 | convention | C-SIG-4 |
| `013101000` | isValid | false | R1 | convention | C-NORM-7 |
| `01310.10a` | isValid | false | R3 | convention | C-NORM-4 |
| `０１３１０１００` | isValid | false | R3 | convention | C-NORM-4 |
| `01310/100` | isValid | false | R2 | convention | C-NORM-3 |
| `00000000` | isValid | true | R5 | convention | Shows the limit: valid shape, existence not checked |
| `generate()` | generate | 8 digits; `isValid` true | R7 | model | Property (oracle) |
| `generate({formatted: true})` | generate | matches `^\d{5}-\d{3}$`; `isValid` true | R6, R7 | model | Property. Depends on R6 (mask from the guide's example) |
| `getAddressInfo("1310100")` | getAddressInfo | error `invalid_input`, no network | R9 | convention | C-NORM-7 |
| `getInfoByAddress("XX", "Sao Paulo", "Paulista")` | getInfoByAddress | error `invalid_argument` | R13 | convention | C-NORM-9 |
| `getInfoByAddress("SP", "Sao", "Pa")` | getInfoByAddress | error `invalid_input` (street with 2 characters) | R13 | convention | 3-character rule (ViaCEP home page) |
| `01310-100` | parse | `01310100` | R2, R16 | convention | Canonical form |
| `01310/100` | parse | error `invalid_input` | R2, R16 | convention | C-NORM-3 |
| `1310100` | parse | error `invalid_input` | R1, R16 | convention | C-NORM-7 |

The results in this table come from the replies recorded in `spec/domains/cep/fixtures` (2026-12-22), not from tests against the network. The `getAddressInfo` and `getInfoByAddress` cases are in `spec/domains/cep/contract.json`.

## Open points

1. **Correios addressing guide body read (resolved).** R1 and R6 become `official`, status `read`: the guide gives eight digits and the example `01311-000`. The body has no ranges per UF, so R8 stays `unconfirmed`.
2. **Mask `00000-000` (R6): resolved by the example.** The guide shows `01311-000` and does not define the mask in words. The error rule and the absence of a partial mask are C-SIG-4 (a convention, which does not lower the label, C-PROV-1). Nothing open.
3. **Ranges per UF (`data.cepRanges`): from open data (Receita CNPJ and DATASUS CNES).** A block is the first five digits of a CEP. A state owns a block when it has at least 5 rows and at least 95% of them (our choice). That gives 32 settled ranges for the 27 states. AM, DF and RO have two each. GO has three: two, and a third that covers one block (72982, settled by CNES alone). 31 runs stay unsupported (R20). Stability: at 3 rows 27 blocks change state, and at 10 rows 131 blocks change. These 158 blocks are unsupported unless CNES settles them alone, and only 72982 passes. CNES agrees with every settled range. The MIT lists are a comparison only, and none is kept in the repo. Under the rule in `cep-lists/README.md` (a block is covered when all 1,000 of its CEPs lie inside one range of the list): brazilian-utils covers 98,900 blocks, 98,231 agree, 0 disagree; massa-br covers 98,390, 97,331 agree, 403 disagree (GO where the table says DF: the Receita and CNES rows in blocks 73001 to 73403 are all DF); kennyaires covers 95,626, 95,032 agree, 0 disagree. Open: the licence (R17), and a source for the 31 unsupported runs. Totals and method: `spec/evidence/cep-receita/README.md`.
4. **Conflict with C-NULL-2 on `getInfoByAddress`.** An earlier proposal asked for `none` with no result. The `network` kind allows `none`, but C-NULL-2 says lists return an empty list. This doc follows C-NULL-2 (R14). Open: confirm this reading. The convention is not changed.
5. **`provider` on `getAddressInfo`. Resolved (DEC-158).** The default is `viaCep`. `provider` is an operation option (C-SIG-7), and each provider has its own default base (R23).
6. **Fields of `CepAddress`. Resolved (DEC-159).** The fields are the ones both providers give (R24), read from the recorded replies. The v1 type in the repo is not a source.
7. **ViaCEP "not found" reply. Resolved (R26).** For a well-formed CEP that is not in use, ViaCEP answers 200 with `{"erro": "true"}` (text). C-ERR-2 cites the same reply with a boolean.
8. **Reply when ViaCEP blocks mass use not read.** Open: does ViaCEP answer 429, 403 or another code when it blocks a client? That decides whether it maps to `rate_limited` or `upstream`.
9. **Minimum 3 characters. Resolved (R13).** The probes with city `Sa` and with street `Pa` gave 400. The minimum holds for both fields.
10. **e-DNE and the free Basic claim (resolved).** The product page (`correios-edne-basica`, read) lists the Basic base as paid (R$ 2.950,00) and says the e-DNE is licensed with use limits. It does not mention the UF range table. The free Basic claim in `dr-parte` (notes 246 and 247) is not supported by that page. The Manual API (`correios-manual-api-busca-cep`, read) needs a commercial contract (section 1.3). R17 records this.
11. **`cep.parse` written (R16). `cep.getState` written (R18 to R22).** The table is `data.cepRanges` (DEC-151).
13. **`cepAberto`** (`apis`, hold for v1.1, token) is not in this doc. See the catalog.
14. **"Validador do CEP Destino" (R4).** The guide body defines a 1-digit validator, computed from the 8 digits of the CEP, for the label data line. Read as a label field and not as a CEP digit, `isValid` stays shape-only. Open: confirm this reading. If the validator goes into `isValid`, R4 and R5 change.
15. **Dot separator (R2).** The guide says the digits of the CEP "não deverão ser sublinhados ou separados por ponto" (when written, not to be underlined or separated by a dot). R2 still accepts `.` on input (C-NORM-3). Open: keep `.` as an input separator, or drop it from the CEP list?
