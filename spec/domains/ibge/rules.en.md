# IBGE (`ibge`)

> Catalog (generated, do not edit): family `apis` · `ibge.listStates` (official, read), `ibge.listRegions` (consensus, cited), `ibge.listMunicipalities` (consensus, cited), `ibge.getMunicipality` (consensus, cited), `ibge.getCnae` (consensus, unconfirmed)
>
> PT-BR is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.

## What it is

The IBGE (Instituto Brasileiro de Geografia e Estatística) publishes the territorial list of Brazil: 27 states (UF), 5 regions and the municipalities. Municipalities have a 7-digit IBGE code, and states a 2-digit code. It also publishes the CNAE, the national classification of economic activities, down to the subclass level (7 digits). This domain covers five calls to two public APIs: the localities API (`/api/v1/localidades`) and the CNAE API (`/api/v2/cnae`). Neither needs a key. Both are network clients in package `apis` (DEC-52, DEC-79).

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `ibge-localidades-api` | IBGE API de localidades (`servicodados.ibge.gov.br/api/v1/localidades`) | 1 | `/estados`: `spec/evidence/ibge-localidades-api.json` (27 items). `/regioes`, `/estados/{UF}/municipios`, `/municipios/{código}`: not in evidence | read (`/estados`); cited (the others) | The evidence copy holds only the states reply. The other paths were recorded live on 2026-12-20 (fixtures). |
| `ibge-cnae-api` | IBGE API CNAE, subclasses (`servicodados.ibge.gov.br/api/v2/cnae`) | 1 | `/subclasses` list: `spec/evidence/ibge-cnae-api.json` (1332 items). `/subclasses/{código}`: live only | read (list); unconfirmed (single path) | The record of `4929902` in the list is equal to the live single reply (2026-12-20). All 1332 ids have 7 digits. |
| `dr-parte` | Secondary research compilation (Dec 2026), Part E public APIs | 2 | Catálogo Técnico, row IBGE Localidades | cited | Gives the base URL of the localities API and says the service is stable and versioned. It does not give the reply shapes, CORS or caching terms. |

Every fixture in `fixtures/` was recorded live with curl on 2026-12-20, except `estados-503-synthetic` and `estados-302-synthetic`, which are synthetic.

What the sources do **not** settle: the reply of the single subclass path, the reply of the regions and municipality paths (only seen live), and what the API answers for a malformed or unknown code (seen live for two cases). Those rules are marked `cited` or `unconfirmed`. The IBGE DTB 2025 files (`ibge-dtb-2025`) list the municipal codes, but they are not parsed, so they are not used here.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `ibge.listStates` | network (`apis`) | `(options?) -> list<State>`, where `State = { ibgeCode: string, uf: string, name: string, region: Region }` and `Region = { ibgeCode: string, code: string, name: string }` | `baseUrl`, `timeout`, `userAgent` (C-NET-2) | `invalid_argument`, `network`, `timeout`, `not_found`, `rate_limited`, `upstream` |
| `ibge.listRegions` | network (`apis`) | `(options?) -> list<Region>` | `baseUrl`, `timeout`, `userAgent` (C-NET-2) | `invalid_argument`, `network`, `timeout`, `not_found`, `rate_limited`, `upstream` |
| `ibge.listMunicipalities` | network (`apis`) | `(uf: uf, options?) -> list<Municipality>`, where `Municipality = { ibgeCode: string, name: string, uf: string }` | `baseUrl`, `timeout`, `userAgent` (C-NET-2) | `invalid_argument`, `network`, `timeout`, `not_found`, `rate_limited`, `upstream` |
| `ibge.getMunicipality` | network (`apis`) | `(code: string, options?) -> optional<Municipality>` | `baseUrl`, `timeout`, `userAgent` (C-NET-2) | `invalid_argument`, `network`, `timeout`, `not_found`, `rate_limited`, `upstream` |
| `ibge.getCnae` | network (`apis`) | `(code: string, options?) -> optional<CnaeSubclass>`, where `CnaeSubclass = { code: string, description: string, classCode: string, observations: list<string> }` | `baseUrl`, `timeout`, `userAgent` (C-NET-2) | `invalid_argument`, `network`, `timeout`, `not_found`, `rate_limited`, `upstream` |

## Normalisation

- `uf` (`listMunicipalities`): C-NORM-9. Trimmed, two ASCII letters, case-insensitive, one of the 27 codes. The canonical form is upper case, and it goes into the URL (R1).
- `code` (`getMunicipality`, `getCnae`): trimmed and with its spaces removed (C-NORM-2, C-NORM-3, DEC-155), then exactly 7 ASCII digits (C-NORM-4). Other separators are not removed: a formatted CNAE such as `49.29-9-02` is `invalid_argument` (Open points, 1) (R2).
- Record ids (`ibgeCode`, `code` of a subclass): the API sends numbers or strings. The record keeps them as text, because they are identifiers (C-NORM-1). `State.uf`, `Municipality.uf` and `Region.code` are the letter codes.
- Nothing else is normalised. Names come back as the API sends them.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `ibge.R1` | The `uf` argument is trimmed, has two ASCII letters (case-insensitive) and is one of the 27 codes. Any other value raises `invalid_argument` (field `uf`) before any request (C-NORM-9) | listMunicipalities | C-NORM-9; C-ERR-2 | convention | n/a |
| `ibge.R2` | The `code` argument of `getMunicipality` and `getCnae` is trimmed, has its spaces removed (C-NORM-2, C-NORM-3, DEC-155), and then has exactly 7 ASCII digits (C-NORM-4). A value of more than 256 code points is refused the same way, before the trim, the removal of spaces or any request (C-NORM-8). Any other value raises `invalid_argument` (field `code`) before any request. The check is needed: the API answered 200 with `[]` for the malformed code `abc` (live, 2026-12-20). This checks the shape only, not a check digit (Open points, 2) | getMunicipality, getCnae | C-NORM-2, C-NORM-4; C-ERR-2 | convention | n/a |
| `ibge.R3` | `listStates` makes a GET to `{baseUrl}/api/v1/localidades/estados`. The reply is a list of 27 objects `{id, sigla, nome, regiao}` | listStates | `ibge-localidades-api`, URL `/estados` and its 27-item body (`spec/evidence/ibge-localidades-api.json`) | official | read |
| `ibge.R4` | `listRegions` makes a GET to `{baseUrl}/api/v1/localidades/regioes`. The reply is a list of 5 objects `{id, sigla, nome}` | listRegions | `ibge-localidades-api`, URL `/regioes` (not in evidence; live, fixture `regioes`, 2026-12-20) | consensus | cited |
| `ibge.R5` | `listMunicipalities` makes a GET to `{baseUrl}/api/v1/localidades/estados/{UF}/municipios`, with the UF in upper case. `getMunicipality` makes a GET to `{baseUrl}/api/v1/localidades/municipios/{code}` | listMunicipalities, getMunicipality | `ibge-localidades-api`, municipality paths (not in evidence; live, fixtures `municipios-rr` and `municipio-boa-vista`) | consensus | cited |
| `ibge.R6` | `getCnae` makes a GET to `{baseUrl}/api/v2/cnae/subclasses/{code}`. The subclass list in evidence has the same shape, but the path with a code was only seen live (fixture `cnae-4929902`) | getCnae | `ibge-cnae-api`, URL `/subclasses` (list in evidence); path with code: live, fixture `cnae-4929902` | consensus | unconfirmed |
| `ibge.R7` | Region: `{ibgeCode: id as text, code: sigla, name: nome}`. State: `{ibgeCode: id as text, uf: sigla, name: nome, region: the Region from regiao}` | listStates, listRegions | `ibge-localidades-api`, body of `/estados` (`spec/evidence/ibge-localidades-api.json`) | official | read |
| `ibge.R8` | Municipality: `{ibgeCode: id as text, name: nome, uf: sigla of the UF in regiao-imediata.regiao-intermediaria.UF}`. The same shape comes from the list and from the code. Do not use `microrregiao`: on 2026-12-20 it was `null` for 1 of the 5,571 municipalities (5101837, Boa Esperança do Norte, MT) | listMunicipalities, getMunicipality | `ibge-localidades-api`, bodies of `/estados/RR/municipios`, `/municipios/1400100` and `/municipios/5101837` (live, fixtures; not in evidence) | consensus | cited |
| `ibge.R9` | CNAE subclass: `{code: id, description: descricao, classCode: id of the class (classe), observations: observacoes}` | getCnae | `ibge-cnae-api`, item `4929902` of the list (`spec/evidence/ibge-cnae-api.json`), equal to the live reply | official | read |
| `ibge.R10` | List order (C-NULL-2): `listStates` by `uf`, `listRegions` by `code`, `listMunicipalities` by `ibgeCode`, in text order. This changes the order of the API, which for states is by IBGE code | listStates, listRegions, listMunicipalities | C-NULL-2 | convention | n/a |
| `ibge.R11` | No result: for a well-formed unknown code, `getMunicipality` and `getCnae` get 200 with `[]` and return none (C-NULL-1). For a valid UF no test saw an empty list; if the API returns one, the result is the empty list (C-NULL-2) | getMunicipality, getCnae, listMunicipalities | live check, fixtures `municipio-inexistente` (`9999999`) and `cnae-inexistente` (`0000000`), 2026-12-20. No source text | convention | unconfirmed |
| `ibge.R12` | Errors (C-ERR-2): a connection failure raises `network`; a timeout raises `timeout`; 404 raises `not_found`; 429 raises `rate_limited` with `retryAfter` from `Retry-After` (seconds or HTTP date, in seconds); 5xx raises `upstream`; any other status, 3xx included, raises `upstream` (the client never follows a redirect, C-NET-6); a body outside the shape of R3 to R9 raises `upstream`. `auth` does not apply: the APIs use no key | all network functions | C-ERR-2; C-NET-3 | convention | n/a |
| `ibge.R13` | GET tries again at most 2 times, only on `network`, `timeout`, 502, 503 and 504, waiting 1 s and then 2 s (C-NET-3) | all network functions | C-NET-3 | convention | n/a |
| `ibge.R14` | Client options (C-NET-2): `baseUrl` (default `https://servicodados.ibge.gov.br`), `timeout` (default 10 s), `userAgent` (default `brasil-interface/<version>`). No key. An unknown option, a `timeout` of 0 or less, a `baseUrl` that is not an absolute `http` or `https` URL or holds a character outside U+0021 to U+007E, a `?`, a `#` or a port outside 1 to 65535, or a `userAgent` that is empty, only spaces or not printable ASCII, raises `invalid_argument` (C-OPT-1, C-NET-2). One final `/` on `baseUrl` is dropped (C-NET-2) | all network functions | C-NET-2; C-OPT-1 | convention | n/a |

Worked example for R2. `getMunicipality("abc")` never reaches the API. Without R2 the API would answer 200 with `[]`, the same answer as for an unknown but well-formed code, so the caller could not tell a typo from "no such municipality".

Worked example for R10. The states reply lists the 27 UFs by IBGE code, which starts `11` (Rondônia). After R10 the list starts with `AC` (IBGE code `12`), then `AL` (`27`), then `AM` (`13`).

## Edge cases

- `uf` `" rr "`: `RR`, the same list as `RR` (R1, C-NORM-9).
- `uf` `"XX"`: `invalid_argument`, no request (R1).
- `code` `"1400100"`: Boa Vista (R5, R8). Code `" 1400100 "`: the same record (R2, C-NORM-2).
- `code` `"5101837"`: Boa Esperança do Norte, `MT`. The reply has `microrregiao` `null`, and the UF comes from `regiao-imediata` (R8).
- `code` `"9999999"` (7 digits, unknown): none (R11).
- `code` `"abc"`: `invalid_argument`, no request (R2). The API would answer `[]`.
- `code` `"140010"` (6 digits): `invalid_argument`, no request (R2).
- CNAE `"4929902"`: the subclass record (R6, R9). CNAE `"0000000"`: none (R11). CNAE `"492990"`: `invalid_argument`, no request (R2).
- 503 on every attempt: three calls (the first and two retries), then `upstream` (R12, R13). Fixture `estados-503-synthetic` is synthetic: the status and body were written by hand.
- 302 to another host: one call, then `upstream`. The client does not follow the `Location` and does not retry (R12, R13). The fixture `estados-302-synthetic` is synthetic.
- 404 on these paths: not seen live (the paths used are fixed, so the caller cannot make a bad path). R12 still maps any 404 to `not_found`. Not fixtured.
- 429 with `Retry-After: 30`: `rate_limited` with `retryAfter` 30 (R12). Not fixtured.

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| (none) | listStates | 27 states, first `{ibgeCode "12", uf "AC", name "Acre", region {ibgeCode "1", code "N", name "Norte"}}`, last `TO` | R3, R7, R10 | official | `ibge-localidades-api`, `/estados` (evidence) |
| (none) | listRegions | 5 regions by code: `CO` (`5`), `N` (`1`), `NE` (`2`), `S` (`4`), `SE` (`3`) | R4, R7, R10 | derived | fixture `regioes`, recorded 2026-12-20 |
| `RR` | listMunicipalities | 15 municipalities, first `{ibgeCode "1400027", name "Amajari", uf "RR"}`, last `{ibgeCode "1400704", name "Uiramutã", uf "RR"}` | R5, R8, R10 | derived | fixture `municipios-rr`, recorded 2026-12-20 |
| ` rr ` | listMunicipalities | the same 15 records | R1, R5 | convention | fixture `municipios-rr`, C-NORM-9 |
| `XX` | listMunicipalities | error `invalid_argument`, no request | R1 | convention | fixture `sem-requisicao` (empty list) |
| `1400100` | getMunicipality | `{ibgeCode "1400100", name "Boa Vista", uf "RR"}` | R5, R8 | derived | fixture `municipio-boa-vista`, recorded 2026-12-20 |
| ` 1400100 ` | getMunicipality | the same record | R2 | convention | fixture `municipio-boa-vista`, C-NORM-2 |
| `5101837` | getMunicipality | `{ibgeCode "5101837", name "Boa Esperança do Norte", uf "MT"}` | R5, R8 | derived | fixture `municipio-sem-microrregiao`, recorded 2026-12-20 |
| `9999999` | getMunicipality | none | R11 | convention | fixture `municipio-inexistente`, recorded 2026-12-20 |
| `abc` | getMunicipality | error `invalid_argument`, no request | R2 | convention | fixture `sem-requisicao` |
| `140010` | getMunicipality | error `invalid_argument`, no request | R2 | convention | fixture `sem-requisicao` |
| `4929902` | getCnae | `{code "4929902", description "TRANSPORTE RODOVIÁRIO COLETIVO DE PASSAGEIROS, SOB REGIME DE FRETAMENTO, INTERMUNICIPAL, INTERESTADUAL E INTERNACIONAL", classCode "49299", observations: 2 texts}` | R6, R9 | official | `ibge-cnae-api`, item `4929902` (evidence) |
| `0000000` | getCnae | none | R11 | convention | fixture `cnae-inexistente`, recorded 2026-12-20 |
| `492990` | getCnae | error `invalid_argument`, no request | R2 | convention | fixture `sem-requisicao` |
| (none) | listStates, three 503 replies | error `upstream` | R12, R13 | convention | fixture `estados-503-synthetic` (synthetic) |
| (none) | listStates, one 302 reply to `http://127.0.0.1` | error `upstream`, one request | R12 | convention | fixture `estados-302-synthetic` (synthetic), C-NET-6 |
| `timeout: 0` | listStates | error `invalid_argument`, no request | R14 | convention | C-NET-2 |
| `baseUrl: servicodados.ibge.gov.br` | listStates | error `invalid_argument`, no request | R14 | convention | C-NET-2 |
| `baseUrl: ftp://servicodados.ibge.gov.br` | listStates | error `invalid_argument`, no request | R14 | convention | C-NET-2 |
| `userAgent: a`, a line break, `X-Other: 1` | listStates | error `invalid_argument`, no request | R14 | convention | C-NET-2 |
| `baseUrl: https://servicodados.ibge.gov.br?a=1` | listStates | error `invalid_argument`, no request | R14 | convention | C-NET-2 |
| `baseUrl: http://[abc]:80` | listStates | error `invalid_argument`, no request | R14 | convention | C-NET-2 |
| `baseUrl: http://[::1]x:80` | listStates | error `invalid_argument`, no request | R14 | convention | C-NET-2 |
| `mode: strict` | listStates | error `invalid_argument`, no request | R14 | convention | C-OPT-1 |
| `baseUrl: https://servicodados.ibge.gov.br/` | listRegions | the same 5 regions | R4, R14 | convention | fixture `regioes`, C-NET-2 |

## Open points

1. **Pending decision: formatted CNAE codes (DEC-90).** The CNAE API takes 7 digits (`4929902`). Documents often write `49.29-9-02`. This doc refuses the formatted form (R2). Options: (a) accept it and remove `.`, `-` and spaces first (C-NORM-3); (b) refuse it, as now. **Recommendation: (b).** The caller formats the code. Option (a) is a few lines, if Pietro wants it.
2. **Municipal code check digit.** R2 checks the shape (7 digits) only. Whether the 7th digit of an IBGE municipal code is a check digit is not in our sources, so it is not checked here. A wrong last digit gets none from the API, if the code is unknown.
3. **Observations in the CNAE record (product choice).** The record keeps the scope notes (`observacoes`), which are long text. The reply also has `atividades`, which is not in the record. **Recommendation:** keep `observations`, drop `atividades`, because the scope notes are what tells a caller whether a subclass fits. Pietro can say otherwise.
4. **Sources to archive.** The regions, municipality and CNAE single-path replies are only seen live (fixtures). To move R4, R5, R6 and R8 to `read`, the replies need an evidence entry. The DTB 2025 files (`ibge-dtb-2025`) would give the municipal list without the API, but they are not parsed.
5. **Not reproduced.** 5xx and 429 replies were not seen live. The 503 fixture is synthetic, and the 429 case has no fixture. No 404 was seen on these paths.
6. **Sort order.** R10 sorts by code, which is a choice (C-NULL-2). The API order is not guaranteed by any source we hold, so the sort keeps the result stable.
