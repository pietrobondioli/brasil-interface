# BCB SGS (`bcbSgs`)

> Catalog (generated, do not edit): family `apis` · `bcbSgs.getSeries` (consensus, unconfirmed), `bcbSgs.selic` (consensus, unconfirmed), `bcbSgs.ipca` (consensus, unconfirmed), `bcbSgs.cdi` (consensus, unconfirmed)
>
> PT-BR is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.

## What it is

SGS (Sistema Gerenciador de Séries Temporais) is the Banco Central do Brasil database of economic series: each series has a numeric code and a list of dated values. The REST API gives the values of one series between two dates. This domain covers that one call (`getSeries`). The API needs no key. It is a network client in package `apis` (DEC-52, DEC-79).

The API has an older SOAP/WSDL service that ends on 15/01/2027 and a new OData API that opened on 15/12/2026 (see Open points). The REST API is not being retired, so this doc specifies REST (DEC-67).

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `dr-parte` | Secondary research compilation (Dec 2026), Part E public APIs | 2 | Catálogo Técnico, row BCB SGS; Diretrizes, item 3 | cited | Gives the REST URL, the mandatory date filters since 26/03/2025 and the 10-year window. Does not give the JSON reply shape, the 404 behaviour or the retry rules. Its note on the OData launch (15/12/2026) is not verified here. |

Every fixture in `fixtures/` was recorded live with curl on 2026-12-20, except `sgs-433-503-synthetic`, which is synthetic.

What the sources do **not** settle: no source text we hold gives the JSON shape of the REST reply, what the API answers for a range with no values, or what it answers for an unknown series. Those rules come from a live check on 2026-12-20 (fixtures in `fixtures/`) and are marked `unconfirmed`. The API's own documentation is not in `spec/evidence`, so it cannot be cited yet (Open points, 4).

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `bcbSgs.getSeries` | network (`apis`) | `(code: int, startDate: date, endDate: date, options?) -> list<SeriesPoint>`, where `SeriesPoint = { date: date, value: decimal }` | `baseUrl`, `timeout`, `userAgent` (C-NET-2) | `invalid_argument`, `invalid_input`, `network`, `timeout`, `not_found`, `rate_limited`, `upstream` |
| `bcbSgs.selic` | network (`apis`) | `(startDate: date, endDate: date, options?) -> list<SeriesPoint>` | `baseUrl`, `timeout`, `userAgent` (C-NET-2) | `invalid_argument`, `invalid_input`, `network`, `timeout`, `not_found`, `rate_limited`, `upstream` |
| `bcbSgs.ipca` | network (`apis`) | `(startDate: date, endDate: date, options?) -> list<SeriesPoint>` | `baseUrl`, `timeout`, `userAgent` (C-NET-2) | `invalid_argument`, `invalid_input`, `network`, `timeout`, `not_found`, `rate_limited`, `upstream` |
| `bcbSgs.cdi` | network (`apis`) | `(startDate: date, endDate: date, options?) -> list<SeriesPoint>` | `baseUrl`, `timeout`, `userAgent` (C-NET-2) | `invalid_argument`, `invalid_input`, `network`, `timeout`, `not_found`, `rate_limited`, `upstream` |

`getSeries` returns the points of one series, in ascending date order. An empty list means no value in the range (R6). `value` is the decimal string from the API, unchanged (R5). `selic` is R11 (series 11, the dataset page gives the unit). `ipca` is R12 (series 433, monthly change, `Var. % mensal`) and `cdi` is R13 (series 12, `% a.d.`). The official source of the codes and units is the BCB SGS web service (DEC-329).

## Normalisation

No identifier normalisation applies. The inputs are checked as follows, before any request:

- `code`: an integer from 1 to 2^53 - 1 (R1).
- `startDate` and `endDate`: ISO dates `YYYY-MM-DD` (C-SIG-10). A date that is not a real day is `invalid_input`. `startDate` after `endDate` is `invalid_argument` (R2).
- Dates are sent to the API as `dd/MM/yyyy`, both inclusive (R4).
- C-NORM-1 to C-NORM-7 do not apply: `code` is an integer and the dates are checked by C-SIG-10. C-NORM-8 (length cap) does not change any result here.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `bcbSgs.R1` | The series code is an integer from 1 to 2^53 - 1. Anything else raises `invalid_argument` before any request | getSeries | C-ERR-2 (bad argument, checked before the request) | convention | n/a |
| `bcbSgs.R2` | `startDate` and `endDate` are ISO dates (C-SIG-10). A date that does not exist raises `invalid_input`. `startDate` after `endDate` raises `invalid_argument`. Both are checked before any request. `startDate` equal to `endDate` is valid (a one-day window) | getSeries, selic, ipca, cdi | C-SIG-10; C-ERR-2 | convention | n/a |
| `bcbSgs.R3` | The range is cut into consecutive windows of at most 10 years. The first window starts at `startDate`. Each next window starts the day after the previous one ends. A window ends on the day before the same day ten years later (on 29 February, the day before 1 March), or on `endDate`, whichever comes first. Windows are requested in date order, one call each | getSeries, selic, ipca, cdi | `dr-parte`, Catálogo Técnico, row BCB SGS (window of 10 years). The split is our choice (convention) | convention | cited |
| `bcbSgs.R4` | Each window is one GET to `{baseUrl}/dados/serie/bcdata.sgs.{code}/dados` with `formato=json`, `dataInicial=dd/MM/yyyy` and `dataFinal=dd/MM/yyyy`. Both dates are sent and both are inclusive. Both are required since 26/03/2025 | getSeries, selic, ipca, cdi | `dr-parte`, Catálogo Técnico, row BCB SGS (REST, mandatory date filters since 26/03/2025) | consensus | cited |
| `bcbSgs.R5` | A success reply is a JSON list of objects `{"data": "dd/MM/yyyy", "valor": "<decimal>"}`. Each becomes `{date: <ISO date>, value: <valor unchanged>}`. The value stays a decimal string: no float conversion, no rounding. `data` and `valor` are JSON strings: any other type is a body outside the shape (R8). The points are sorted by date (C-NULL-2) | getSeries, selic, ipca, cdi | `dr-parte` (endpoint only); reply shape: live check, fixture `sgs-433-2024-q1` (2026-12-20). No source text states the shape | consensus | unconfirmed |
| `bcbSgs.R6` | A window with no values answers 404 with a JSON body `{"erro": {...}}` (detail `Value(s) not found`). Only an object in `erro` counts: `{"erro": []}` is not this answer, it raises `not_found` (R7). That window gives no points. If no window gives points, the result is the empty list (C-NULL-2) | getSeries, selic, ipca, cdi | live check, fixture `sgs-433-sem-dados` (2026-12-20). No source text | convention | unconfirmed |
| `bcbSgs.R7` | A series that does not exist answers 404 with the text body `A serie nao existe!`. That 404 raises `not_found`. Any other 404 also raises `not_found` | getSeries, selic, ipca, cdi | live check, fixture `sgs-999999999` (2026-12-20). No source text | convention | unconfirmed |
| `bcbSgs.R8` | Errors (C-ERR-2): a connection or DNS failure raises `network`; a timeout raises `timeout`; 429 raises `rate_limited` with `retryAfter` from the `Retry-After` header (seconds or HTTP date, given in seconds); 5xx raises `upstream`; any other status, 3xx included (the client never follows a redirect, C-NET-6), and a body outside the R5 shape (a `valor` that is not a decimal included), raises `upstream`. `auth` does not apply: the API uses no key | getSeries, selic, ipca, cdi | C-ERR-2; C-NET-3 | convention | n/a |
| `bcbSgs.R9` | GET retries at most 2 times, only on `network`, `timeout`, 502, 503 and 504, waiting 1 s before the first retry and 2 s before the second (C-NET-3). After that the error is the one from R8. | getSeries, selic, ipca, cdi | C-NET-3 | convention | n/a |
| `bcbSgs.R10` | Client options (C-NET-2): `baseUrl` (default `https://api.bcb.gov.br`), `timeout` (default 10 s), `userAgent` (default `brasil-interface/<version>`). No key. An unknown option, a `timeout` of 0 or less, a `baseUrl` that is not an absolute `http` or `https` URL or holds a character outside U+0021 to U+007E, a `?`, a `#` or a port outside 1 to 65535, or a `userAgent` that is empty, only spaces or not printable ASCII, raises `invalid_argument` (C-OPT-1, C-NET-2). One final `/` on `baseUrl` is dropped (C-NET-2) | getSeries, selic, ipca, cdi | C-NET-2; C-OPT-1 | convention | n/a |
| `bcbSgs.R11` | `selic` is `getSeries` with code 11, with the same arguments, options and checks (R2 to R10). Series 11 is the Selic rate: the average adjusted rate of overnight repo operations backed by federal bonds. It is published in % a.d. (per day): each value is one day's rate, not an annual rate. | selic | `bcb-dados-abertos-selic-11` (dataset page of series 11, Portal de Dados Abertos), `bcb-sgs-soap-11` (getUltimoValorXML reply: NOME 'Taxa de juros - Selic', PERIODICIDADE D, UNIDADE '% a.d.') | consensus | read |
| `bcbSgs.R12` | `ipca` is `getSeries` with code 433, with the same arguments, options and checks (R2 to R10). Series 433 is the IPCA. Each value is the change for one month, in percent (not an index, not an annual rate). The BCB SGS web service gives the name `Índice nacional de preços ao consumidor-amplo (IPCA)`, periodicity M, unit `Var. % mensal`. Official source: `bcb-sgs-soap-433` (request and reply saved in spec/evidence). | ipca | `bcb-sgs-soap-433` (getUltimoValorXML reply: NOME, PERIODICIDADE M, UNIDADE 'Var. % mensal') | consensus | read |
| `bcbSgs.R13` | `cdi` is `getSeries` with code 12, with the same arguments, options and checks (R2 to R10). Series 12 is the CDI rate. Each value is one day's rate, in % a.d., not an annual rate. The BCB SGS web service gives the name `Taxa de juros - CDI`, periodicity D, unit `% a.d.`. Official source: `bcb-sgs-soap-12` (request and reply saved in spec/evidence). | cdi | `bcb-sgs-soap-12` (getUltimoValorXML reply: NOME 'Taxa de juros - CDI', PERIODICIDADE D, UNIDADE '% a.d.') | consensus | read |

Worked example for R3. For `startDate` 2012-02-29 and `endDate` 2030-01-01 the windows are 2012-02-29 to 2022-02-28, then 2022-03-01 to 2030-01-01. The first window ends the day before 1 March 2022 (the same day ten years after 29 February 2012 does not exist). Derived from R3 (convention), not from a source.

Worked example for R4. `getSeries(433, 2024-01-01, 2024-03-31)` makes one call: `GET https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?formato=json&dataInicial=01/01/2024&dataFinal=31/03/2024`. The reply (fixture `sgs-433-2024-q1`) is `[{"data":"01/01/2024","valor":"0.42"},{"data":"01/02/2024","valor":"0.83"},{"data":"01/03/2024","valor":"0.16"}]`, which R5 maps to three points.

## Edge cases

- Code `0`: `invalid_argument`, no request (R1).
- Code `9007199254740992` (2^53): `invalid_argument`, no request (R1).
- Code `0` with `startDate` `2024-02-30`: `invalid_argument`. The code is checked before the dates (C-SIG-12).
- Code `999999999`: `not_found` (R7). The same range for code `433` would return values.
- `startDate` `2024-02-30`: `invalid_input`, no request (R2).
- `startDate` `2024-03-31`, `endDate` `2024-01-01`: `invalid_argument`, no request (R2).
- `startDate` equal to `endDate` (`2024-01-01` both): one call, one point `{2024-01-01, "0.42"}` (R2, R4, R5).
- A range with no values (`1900-01-01` to `1900-12-31`): 404 with the JSON body, so the result is `[]` (R6). Not `not_found`.
- A range of 12 years (`2010-01-01` to `2021-12-31`): two calls, `2010-01-01` to `2019-12-31` and `2020-01-01` to `2021-12-31`, joined in that order (R3). 144 points.
- A range of exactly 10 years (`2010-01-01` to `2019-12-31`): one call, no split (R3).
- A range of 10 years and one day (`2010-01-01` to `2020-01-01`): two calls, the second with one day (R3).
- 503 on every attempt: three calls (the first and two retries), then `upstream` (R8, R9). Fixture `sgs-433-503-synthetic` is synthetic: the status and body are written by hand, not recorded.
- 429 with `Retry-After: 30`: `rate_limited` with `retryAfter` 30 (R8). Not fixtured.
- A `valor` that is not a decimal string (for example `"n/d"`): `upstream` (R8). Not seen live: a rule of our own.
- Unknown option (`{ "mode": "strict" }`): `invalid_argument` (R10, C-OPT-1).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `433`, `2024-01-01`, `2024-03-31` | getSeries | `[{2024-01-01, "0.42"}, {2024-02-01, "0.83"}, {2024-03-01, "0.16"}]` | R4, R5 | derived | fixture `sgs-433-2024-q1`, recorded 2026-12-20 |
| `433`, `2024-01-01`, `2024-01-01` | getSeries | `[{2024-01-01, "0.42"}]` | R2, R4, R5 | derived | fixture `sgs-433-um-dia`, recorded 2026-12-20 |
| `433`, `1900-01-01`, `1900-12-31` | getSeries | `[]` | R4, R6 | convention | fixture `sgs-433-sem-dados`, recorded 2026-12-20 |
| `999999999`, `2024-01-01`, `2024-03-31` | getSeries | error `not_found` | R4, R7 | convention | fixture `sgs-999999999`, recorded 2026-12-20 |
| `433`, `2010-01-01`, `2021-12-31` | getSeries | 144 points, from 2010-01-01 (`"0.75"`) to 2021-12-01 (`"0.73"`); two calls | R3, R4, R5 | derived | fixture `sgs-433-2010-2021`, recorded 2026-12-20 |
| `433`, `2024-01-01`, `2024-03-31`, three 503 replies | getSeries | error `upstream` | R8, R9 | convention | fixture `sgs-433-503-synthetic` (synthetic) |
| `0`, `2024-01-01`, `2024-03-31` | getSeries | error `invalid_argument`, no request | R1 | convention | fixture `sem-requisicao` (empty list) |
| `433`, `2024-02-30`, `2024-03-31` | getSeries | error `invalid_input`, no request | R2 | convention | fixture `sem-requisicao` |
| `433`, `2024-03-31`, `2024-01-01` | getSeries | error `invalid_argument`, no request | R2 | convention | fixture `sem-requisicao` |
| `9007199254740992`, `2024-01-01`, `2024-03-31` | getSeries | error `invalid_argument`, no request | R1 | convention | fixture `sem-requisicao` |
| `0`, `2024-02-30`, `2024-03-31` | getSeries | error `invalid_argument`, no request | R1, R2 | convention | C-SIG-12 |
| `433`, `9995-01-01`, `9999-12-31` | getSeries | `[]`, one call: the window does not pass year 9999 | R3, R6 | convention | fixture `sgs-433-fim-do-calendario`, recorded 2026-12-20 |
| `433`, `2024-01-01`, `2024-01-01`, `timeout: 0` | getSeries | error `invalid_argument`, no request | R10 | convention | C-NET-2 |
| `433`, `2024-01-01`, `2024-01-01`, `baseUrl: api.bcb.gov.br` | getSeries | error `invalid_argument`, no request | R10 | convention | C-NET-2 |
| `433`, `2024-01-01`, `2024-01-01`, `baseUrl: https://api.bcb.gov.br/a b` | getSeries | error `invalid_argument`, no request | R10 | convention | C-NET-2 |
| `433`, `2024-01-01`, `2024-01-01`, `baseUrl: https://api.bcb.gov.br/` | getSeries | `[{2024-01-01, "0.42"}]` | R4, R10 | convention | fixture `sgs-433-um-dia`, C-NET-2 |

The 144-point example is a fixture case: its expected list is the two replies joined in order, sorted by date. Its last value is `"0.73"` on 2021-12-01 (fixture `sgs-433-2010-2021`, second reply).

## Open points

1. **Pending decision: OData or REST (DEC-89).** The research (`dr-parte`) says the SOAP/WSDL service ends 15/01/2027, a new OData API opened 15/12/2026, and REST stays. The OData docs (`www3.bcb.gov.br/sgspub/rest/odata-docs`) returned HTTP 403 from the environment where these fixtures were recorded, so OData is unverified. Options: (a) REST now, OData later after a live test; (b) OData now. **Recommendation: (a).** DEC-67 already says REST, with OData only after a live test. This doc specifies REST. Revisit when an OData reply has been recorded.
2. **Pending decision: type of `code` (DEC-89).** C-NORM-1 says identifiers are strings, never integers. This doc takes `code` as an `int`, as the catalog lead gives it. **Recommendation: keep `int`.** A series number has no leading zeros, and the API path takes a number. If C-NORM-1 is read strictly, `code` becomes a string of digits with no leading zero, and R1 changes with it.
3. **Window limit depends on the series.** On 2026-12-20 the monthly series 433 answered one call for 1900-01-01 to 2030-12-31 (no error), so the 10-year limit did not apply to it. The daily series 11 answered 406 with `"O sistema aceita uma janela de consulta de, no máximo, 10 anos em séries de periodicidade diária"` for 2010-01-01 to 2020-12-31. R3 still splits every series, as the brief asks. Splitting only daily series would save calls, but the client would need the series periodicity, which the API does not return in the reply. **Recommendation: keep splitting every series.**
4. **Source gap.** No source in `sources.json` describes the SGS REST API itself (reply shape, 404 cases, retries). Proposed id: bcb-sgs-rest (not in sources.json, so not backticked), issuer BCB, Tier 1, URL `https://api.bcb.gov.br/dados/serie/`. With an evidence entry that holds the recorded replies, R5 to R7 can move to `read`.
5. **404 signals.** The two 404 shapes (JSON `erro` for no values, text for an unknown series) come from two samples each. R6 keys on the JSON `erro` object and not on its text. If the API changes these bodies, R6 and R7 must be checked again.
6. **Other series codes.** `selic` (11), `ipca` (433) and `cdi` (12) have an official source: the BCB SGS web service (`getUltimoValorXML`) gives the name, periodicity and unit of each series (DEC-329). The request and reply are saved in spec/evidence (`bcb-sgs-soap-11`, `bcb-sgs-soap-12`, `bcb-sgs-soap-433`). That source is evidence only: the packages use the REST API. The open data portal has no dataset for series 12 (404), and the live values of 11 and 12 are equal on 2024-01-02 to 05, so the name is what separates the two series.
7. **Not reproduced.** 5xx and 429 replies were not seen live. The 503 fixture is synthetic, and 429 has no fixture.
8. **Not seen live.** A `valor` of `null` or `""` was not seen. R8 maps any non-decimal value to `upstream`, as our own reading.
