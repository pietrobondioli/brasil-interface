# BCB Focus (`bcbFocus`)

> Catalog (generated, do not edit): family `apis` · `bcbFocus.getExpectations` (consensus, unconfirmed)

## What it is

The Focus bulletin publishes market expectations. `getExpectations` reads every annual row of one indicator (for example `IPCA`) through the BCB Olinda (OData) service. It is a network client (`apis`), no key (DEC-324, DEC-325, DEC-328).

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `bcb-olinda-expectativas-metadata` | Olinda Expectativas (Focus) service metadata (OData $metadata) | 1 | https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/$metadata | read | Gives the entity set ExpectativasMercadoAnuais with type ExpectativaMercadoAnual (Indicador, IndicadorDetalhe, Data, DataReferencia, Media, Mediana, DesvioPadrao, Minimo, Maximo, numeroRespondentes, baseCalculo). Fetched 2026-12-23. |
| `bcb-olinda-expectativas-docs` | Olinda Expectativas (Focus) service documentation (template page) | 1 | https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/documentacao | read | The page is a client-side template with no values, the same as the PTAX page. Fetched 2026-12-23. |

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `bcbFocus.getExpectations` | network (`apis`) | `(indicator: string, options?) -> list<Expectation>` | `baseUrl`, `timeout`, `userAgent` (C-NET-2) | `invalid_argument`, `invalid_input`, `network`, `timeout`, `not_found`, `rate_limited`, `upstream` |

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `bcbFocus.R1` | `indicator` is a string (C-NORM-1; any other value, or text with a lone surrogate, raises `invalid_input`, field `indicator`). More than 256 code points, counted on the text as given before its ends are trimmed (C-NORM-8), raises `invalid_argument` (field `indicator`). It is trimmed (C-NORM-2). Empty after that raises `invalid_argument` (field `indicator`). Otherwise the text is sent as it is: no case folding (C-NORM-5 does not apply), and the match is exact. `IPCA` finds rows; `ipca` finds none (live check on 2026-12-23). | getExpectations | C-NORM-1, C-NORM-2, C-NORM-8, C-ERR-2; C-NORM-5 does not apply (no case in the names) | convention | n/a |
| `bcbFocus.R2` | `getExpectations` makes one GET to `{baseUrl}/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais` with the query `$filter=Indicador eq '<value>'&$orderby=Data desc,DataReferencia desc&$format=json`. `<value>` is the indicator with every single quote doubled (an OData string literal), then percent-encoded as a query value (RFC 3986): ASCII letters, ASCII digits and `-._~` stay; any other byte becomes `%XX` of its UTF-8 bytes, so a space is `%20` and a quote is `%27`. Live check on 2026-12-23: `IPCA''X` (quote doubled) gives an empty list, with no error. | getExpectations | `bcb-olinda-expectativas-metadata` (entity set and parameters); `bcb-olinda-expectativas-docs` (`$filter`, `$orderby`, `$format`); quote doubling checked live | convention | unconfirmed |
| `bcbFocus.R3` | A success reply is a JSON object with a `value` list. Each item becomes an `Expectation`: `indicator` (`Indicador`, text), `detail` (`IndicadorDetalhe`, text or none), `surveyDate` (`Data`, ISO date), `referenceYear` (`DataReferencia`, text, the year), `mean` (`Media`), `median` (`Mediana`), `standardDeviation` (`DesvioPadrao`), `min` (`Minimo`) and `max` (`Maximo`) as `decimal` (the JSON number's text, with no trailing zeros in the fraction and no final point: `13.50` becomes `13.5` and `13.0` becomes `13`; an exponent is `upstream`, as in brasilApi.R18); `respondents` (`numeroRespondentes`, count or none) and `baseCount` (`baseCalculo`, count). A count is a JSON number written as a whole number, with or without zeros after a point (`118` and `118.0` give 118), from 0 to 2^53 - 1 (9007199254740991). Any other value (`118.5`, an exponent such as `1e2`, a negative number, above 2^53 - 1) raises `upstream`. A field that is missing or of the wrong type raises `upstream`. `min`, `max`, `detail` and `respondents` may be `null`, and then the field is none; a missing key is not `null`. Live check on 2026-12-23 for IPCA (49,112 rows): `Minimo` and `Maximo` are null in 1,322 rows, `numeroRespondentes` is null in 16,572, and `IndicadorDetalhe` is null in every row. No count is negative (`numeroRespondentes` 1 to 160, `baseCalculo` 0 to 1). | getExpectations | `bcb-olinda-expectativas-metadata` (types); nulls checked live on 2026-12-23, fixture `focus-ipca-recorte` (cut) | consensus | unconfirmed |
| `bcbFocus.R4` | The list keeps the service order (`Data` descending, then `DataReferencia` descending). The function makes one request and reads every row: it sends no `$top` or `$skip`, and the service gives no link to a next page. IPCA on 2026-12-23 came back with 49,112 rows, about 10.6 MB, under the 32 MiB cap (C-NET-3). A caller that wants one year filters the list afterwards. | getExpectations | live check 2026-12-23 (49,112 rows, no next link); fixture `focus-ipca-recorte` | convention | unconfirmed |
| `bcbFocus.R5` | An indicator with no annual rows, or one the service does not know, gives an empty list (C-NULL-2). Live check on 2026-12-23: `XYZ` gave `{"value": []}` with HTTP 200; `IPCA Administrados` gave 36,737 rows. | getExpectations | C-NULL-2; live checks, fixtures `focus-xyz`, `focus-ipca-minusculo` | consensus | unconfirmed |
| `bcbFocus.R6` | Errors (C-ERR-2): a connection or DNS failure raises `network`; a timeout raises `timeout`; 429 raises `rate_limited` with `retryAfter` from the `Retry-After` header; 404 raises `not_found`; 5xx and 400 raise `upstream` (live check on 2026-12-23: a malformed `$filter` returns 400 with a text `mensagem`, and the client never sends one); any other status, 3xx included (C-NET-6), and a body outside the R3 shape raise `upstream`. | getExpectations | C-ERR-2; C-NET-6; live 400 for a malformed filter (2026-12-23) | convention | n/a |
| `bcbFocus.R7` | GET retries at most 2 times, only on `network`, `timeout`, 502, 503 and 504, waiting 1 s and then 2 s (C-NET-3). Options (C-NET-2, C-OPT-1): `baseUrl` (default `https://olinda.bcb.gov.br`), `timeout` (default 10 s) and `userAgent` (default `brasil-interface/<version>`). An unknown option or a bad value raises `invalid_argument` (field: the option name) before any request. | getExpectations | C-NET-2; C-NET-3; C-OPT-1 | convention | n/a |
| `bcbFocus.R8` | Check order (C-SIG-12): options first, then `indicator`. The first failure decides the error. | getExpectations | C-SIG-12; C-OPT-1 | convention | n/a |

## Edge cases

- `IPCA` finds rows; `ipca` finds none (R1, DEC-325).
- `IPCA'X` is sent as `IPCA''X` in the query and gives an empty list (R2).
- An indicator of 257 code points: `invalid_argument` (C-NORM-8). Only spaces: `invalid_argument`.
- `IPCA` has about 49 thousand rows and ~10.6 MB, with no paging (R4). The fixture keeps only the first three rows, marked as a cut.
- `IPCA Administrados` has 36,737 rows (live check on 2026-12-23).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `"IPCA"` | getExpectations | `[{"indicator": "IPCA", "detail": null, "surveyDate": "2026-12-18", "referenceYear": "2030", "mean": "3.8708", "median": "3.95", "standardDeviation": "0.5804", "min": "3", "max": "6.78", "respondents": 118, "baseCount": 0}, {"indicator": "IPCA", "detail": null, "surveyDate": "2026-12-18", "referenceYear": "2030", "mean": "3.8392", "median": "3.9", "standardDeviation": "0.4966", "min": "3", "max": "5", "respondents": 78, "baseCount": 1}, {"indicator": "IPCA", "detail": null, "surveyDate": "2026-12-18", "referenceYear": "2029", "mean": "3.9322", "median": "4", "standardDeviation": "0.5178", "min": "3", "max": "6.05", "respondents": 123, "baseCount": 0}]` | R2, R3, R4 | derived | fixture `focus-ipca-recorte` |
| `"  IPCA "` | getExpectations | `[{"indicator": "IPCA", "detail": null, "surveyDate": "2026-12-18", "referenceYear": "2030", "mean": "3.8708", "median": "3.95", "standardDeviation": "0.5804", "min": "3", "max": "6.78", "respondents": 118, "baseCount": 0}, {"indicator": "IPCA", "detail": null, "surveyDate": "2026-12-18", "referenceYear": "2030", "mean": "3.8392", "median": "3.9", "standardDeviation": "0.4966", "min": "3", "max": "5", "respondents": 78, "baseCount": 1}, {"indicator": "IPCA", "detail": null, "surveyDate": "2026-12-18", "referenceYear": "2029", "mean": "3.9322", "median": "4", "standardDeviation": "0.5178", "min": "3", "max": "6.05", "respondents": 123, "baseCount": 0}]` | R1, R2, R3 | derived | fixture `focus-ipca-recorte` |
| `"ipca"` | getExpectations | `[]` | R1, R5 | derived | fixture `focus-ipca-minusculo` |
| `"IPCA'X"` | getExpectations | `[]` | R2, R5 | derived | fixture `focus-ipca-aspas` |
| `"XYZ"` | getExpectations | `[]` | R5 | derived | fixture `focus-xyz` |
| `null` | getExpectations | error `invalid_input` | R1 | convention | no request (empty fixture) |
| `42` | getExpectations | error `invalid_input` | R1 | convention | no request (empty fixture) |
| `""` | getExpectations | error `invalid_argument` | R1 | convention | no request (empty fixture) |
| `"  
　  "` | getExpectations | error `invalid_argument` | R1 | convention | no request (empty fixture) |
| `"xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"` | getExpectations | error `invalid_argument` | R1 | convention | no request (empty fixture) |
| `"IPCA", options {"timeout": 0}` | getExpectations | error `invalid_argument` | R7 | convention | no request (empty fixture) |
| `null, options {"timeout": 0}` | getExpectations | error `invalid_argument` | R7, R8 | convention | no request (empty fixture) |
| `"IPCA", options {"mode": "strict"}` | getExpectations | error `invalid_argument` | R7 | convention | no request (empty fixture) |
| `"IPCA"` | getExpectations | error `upstream` | R6 | convention | fixture `focus-ipca-400-sintetico` |

## Open points

1. The IPCA reply is large (R4). There is no year argument: a caller that wants one year filters the list (DEC-324). If that hurts, the next step is a year argument with `$filter`, in a separate decision.
2. There is no table of indicator names (DEC-325). The known names come from the `DatasReferencia` set and may change.
3. The fixture with real rows is a cut of the first three IPCA rows (2026-12-23), not a full reply.
