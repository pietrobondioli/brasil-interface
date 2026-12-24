# BrasilAPI (`brasilApi`)

> Catalog (generated, do not edit): family `apis` · `brasilApi.cnpj` (consensus, read), `brasilApi.banks` (consensus, read), `brasilApi.ddd` (consensus, read), `brasilApi.holidays` (consensus, read), `brasilApi.fipe` (consensus, read), `brasilApi.isbn` (consensus, read), `brasilApi.ncm` (consensus, read), `brasilApi.pixParticipants` (consensus, read), `brasilApi.registroBrAvailability` (consensus, read), `brasilApi.rates` (consensus, read), `brasilApi.cptec` (consensus, read)

> The PT-BR text is normative (C-DOC-1). This file must carry the same rule ids.

## What it is

BrasilAPI is a community service that puts Brazilian public data behind one API. This family is its network client (`apis`). Each function calls one BrasilAPI address and returns a record or a list. No key.

BrasilAPI is the source of the reply shape for this family (DEC-157). It is not a legal rule source: no rule here says what the law requires, and BrasilAPI is not cited for a CEP or document rule (DEC-53).

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `brasilapi` | BrasilAPI | 2 | Live replies of 2026-12-22, recorded in `spec/domains/brasilApi/fixtures` | read | Community service, in beta, no SLA. A 404 reply can mix "does not exist" and "service down" (see `cep` R20). FIPE answered 500 at recording time. |

## Functions

| Id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `brasilApi.cnpj` | network (`apis`) | `(cnpj: string, options?) -> CnpjInfo` | client options: `baseUrl`, `timeout`, `userAgent` (R1) | `invalid_argument`, `invalid_input`, `not_found`, `network`, `timeout`, `rate_limited`, `upstream` |
| `brasilApi.banks` | network (`apis`) | `(options?) -> list<Bank>` | client options: `baseUrl`, `timeout`, `userAgent` (R1) | `invalid_argument`, `network`, `timeout`, `rate_limited`, `upstream` |
| `brasilApi.ddd` | network (`apis`) | `(ddd: string, options?) -> DddInfo \| none` | client options: `baseUrl`, `timeout`, `userAgent` (R1) | `invalid_argument`, `invalid_input`, `network`, `timeout`, `rate_limited`, `upstream` |
| `brasilApi.holidays` | network (`apis`) | `(year: int, options?) -> list<Holiday>` | client options: `baseUrl`, `timeout`, `userAgent` (R1) | `invalid_argument`, `not_found`, `network`, `timeout`, `rate_limited`, `upstream` |
| `brasilApi.fipe` | network (`apis`) | `(options?) -> list<FipeBrand>` | client options: `baseUrl`, `timeout`, `userAgent` (R1) | `invalid_argument`, `network`, `timeout`, `rate_limited`, `upstream` |
| `brasilApi.isbn` | network (`apis`) | `(isbn: string, options?) -> IsbnBook` | client options: `baseUrl`, `timeout`, `userAgent` (R1) | `invalid_argument`, `invalid_input`, `not_found`, `network`, `timeout`, `rate_limited`, `upstream` |
| `brasilApi.ncm` | network (`apis`) | `(code: string, options?) -> NcmCode \| none` | client options: `baseUrl`, `timeout`, `userAgent` (R1) | `invalid_argument`, `network`, `timeout`, `rate_limited`, `upstream` |
| `brasilApi.pixParticipants` | network (`apis`) | `(options?) -> list<PixParticipant>` | client options: `baseUrl`, `timeout`, `userAgent` (R1) | `invalid_argument`, `network`, `timeout`, `rate_limited`, `upstream` |
| `brasilApi.registroBrAvailability` | network (`apis`) | `(domain: string, options?) -> DomainAvailability` | client options: `baseUrl`, `timeout`, `userAgent` (R1) | `invalid_argument`, `network`, `timeout`, `rate_limited`, `upstream` |
| `brasilApi.rates` | network (`apis`) | `(options?) -> list<Rate>` | client options: `baseUrl`, `timeout`, `userAgent` (R1) | `invalid_argument`, `network`, `timeout`, `rate_limited`, `upstream` |
| `brasilApi.cptec` | network (`apis`) | `(cityId: int, options?) -> CptecForecast \| none` | client options: `baseUrl`, `timeout`, `userAgent` (R1) | `invalid_argument`, `network`, `timeout`, `rate_limited`, `upstream` |

All functions are network operations (C-NET-1): async in TS and Dart, sync in Python, Java, PHP, Go, Ruby and Rust, with the `Async` suffix in C#, and a plain call in Elixir. Each client takes `baseUrl`, `timeout` (10 s), `userAgent` and no key (C-NET-2).

## Normalisation

Identifiers go through C-NORM-1 to C-NORM-8 before any request. A value of more than 256 code points, counted before `trim`, raises `invalid_argument` (field of the argument) before any request, with the rule of that argument (R3, R6, R11, R13, R16), not R1, which is about the client options. This covers `cnpj`, `ddd`, `isbn`, `ncm` and `registroBrAvailability`. Each function then has its own rule (R3, R6, R8, R11, R13, R16, R19).

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `brasilApi.R1` | Client options (C-NET-2): `baseUrl` (default `https://brasilapi.com.br`), `timeout` (default 10 s), `userAgent` (default `brasil-interface/<version>`). No key. An unknown option, a `timeout` of 0 or less, a `baseUrl` that is not an absolute `http` or `https` URL or holds a character outside U+0021 to U+007E, a `?`, a `#` or a port outside 1 to 65535, or a `userAgent` that is empty, only spaces or not printable ASCII, raises `invalid_argument` (C-OPT-1, C-NET-2). One final `/` on `baseUrl` is dropped (C-NET-2). | all | convention, C-OPT-1 / C-NET-2 | convention | - |
| `brasilApi.R2` | Network errors (C-ERR-2) and retries (C-NET-3, C-NET-6). A 404 reply gives `not_found`, unless the function's rule says `none`. A 400 reply gives `invalid_input` where the function's rule says so (R3, R6, R11: the service refuses an identifier that the library cannot check), and `upstream` otherwise. The CEP lookup is checked before the request (cep.R9), so a 400 from `/api/cep/v2/{cep}` is `upstream` (cep.R12). A 429 reply gives `rate_limited`, with `retryAfter` in seconds when the `Retry-After` header comes. A 3xx reply gives `upstream`, and the client does not follow the redirect. A 5xx without a kind of its own gives `upstream`, and so does a body outside the shape the function's rule gives. GET requests are repeated at most 2 times, only on `network`, `timeout`, 502, 503 and 504, waiting 1 s and then 2 s. | all | convention, C-ERR-2 / C-NET-3 | convention | - |
| `brasilApi.R3` | `cnpj` is trimmed, and the separators `.`, `/`, `-` and spaces are removed (C-NORM-3). Exactly 14 ASCII digits must remain (C-NORM-4). Letters are refused, because this route takes the numeric form only: an alphanumeric CNPJ raises `invalid_argument` (field `cnpj`) before any request. Then the function makes a GET to `{baseUrl}/api/cnpj/v1/{cnpj}`. If the service refuses the number (wrong check digit, 400 reply), the function raises `invalid_input`. The library does not check the check digit itself (C-SIG-2). | cnpj | convention, C-NORM-3 / C-NORM-4 | convention | - |
| `brasilApi.R4` | A 200 reply from `/api/cnpj/v1/{cnpj}` becomes `CnpjInfo`: `cnpj` (`cnpj`), `legalName` (`razao_social`), `tradeName` (`nome_fantasia`, empty text when there is none), `status` (`descricao_situacao_cadastral`), `openedOn` (`data_inicio_atividade`, ISO date or null), `city` (`municipio`), `uf` (`uf`) and `zipCode` (`cep`, 8 digits). There is no `none`: a CNPJ without a record, if the service answers 404, is `not_found` (not confirmed, see Open points). | cnpj | `brasilapi`, fixture cnpj-banco-do-brasil (live reply, 2026-12-22) | consensus | read |
| `brasilApi.R5` | `banks` makes a GET to `{baseUrl}/api/banks/v1`. Each item of the list becomes `Bank`: `ispb` (`ispb`), `name` (`name`), `code` (`code`, integer, or null for an institution with no COMPE code) and `fullName` (`fullName`). The list is sorted by `ispb`, in text order (C-NULL-2). An empty list stays empty. | banks | `brasilapi`, fixture bancos-trecho-synthetic (slice of the live reply, 2026-12-22) | consensus | read |
| `brasilApi.R6` | `ddd` is trimmed and has exactly 2 ASCII digits (C-NORM-4). Any other value raises `invalid_argument` (field `ddd`) before any request. Two digits the service refuses (`00`, 400 reply) raise `invalid_input`. The function makes a GET to `{baseUrl}/api/ddd/v1/{ddd}`. | ddd | convention, C-NORM-3 / C-NORM-4 | convention | - |
| `brasilApi.R7` | A 200 reply becomes `DddInfo`: `state` (field `state`, the UF) and `cities` (field `cities`, list of names in the order of the reply). A 404 reply (`DDD_NOT_FOUND`) gives `none` (C-NULL-1): the service says the DDD does not exist. | ddd | `brasilapi`, fixtures ddd-11 and ddd-10-inexistente (live replies, 2026-12-22) | consensus | read |
| `brasilApi.R8` | `year` is an integer from 1900 to 2199, inclusive: the range the service says it supports. Any other value raises `invalid_argument` (field `year`) before any request. The function makes a GET to `{baseUrl}/api/feriados/v1/{year}`, with the year written without leading zeros. | holidays | convention, see statement | convention | - |
| `brasilApi.R9` | A 200 reply is a list of holidays. Each item becomes `Holiday`: `date` (`date`, ISO date), `name` (`name`) and `category` (`type`, for example `national`). The field `weekday` is not part of the record. The list is sorted by `date` and then by `name` (C-NULL-2). | holidays | `brasilapi`, fixtures feriados-2026 and brasilapi-500-synthetic (live reply, 2026-12-22) | consensus | read |
| `brasilApi.R10` | `fipe` makes a GET to `{baseUrl}/api/fipe/marcas/v1`. The reply is a list of brands `{nome, valor}`. Each item becomes `FipeBrand`: `code` (`valor`, text) and `name` (`nome`). The list is sorted by `code`, in text order. The price lookup by FIPE code is not specified: the source answered 500 on every recording try (DEC-161). | fipe | `brasilapi`, fixture fipe-marcas (live reply, 2026-12-22) | consensus | read |
| `brasilApi.R11` | `isbn` is trimmed, and spaces and hyphens are removed. Either 10 characters remain (9 digits and a final `X` or `x`, which becomes `X`) or 13 ASCII digits (C-NORM-4, C-NORM-5). Any other form raises `invalid_argument` (field `isbn`) before any request. The function makes a GET to `{baseUrl}/api/isbn/v1/{isbn}`. An ISBN with a wrong check digit (400 reply) raises `invalid_input`. | isbn | convention, C-NORM-3 / C-NORM-4 | convention | - |
| `brasilApi.R12` | A 200 reply becomes `IsbnBook`: `isbn` (`isbn`, always 13 digits in the reply), `title` (`title`), `subtitle` (`subtitle`, text or null), `authors` (`authors`, list of text), `publisher` (`publisher`, text or null) and `year` (`year`, integer or null). The other fields of the reply are not part of the record. A 404 reply gives `not_found` (not confirmed, see Open points). | isbn | `brasilapi`, fixtures isbn-9788535902778, isbn-8535902775 (live replies, 2026-12-22) | consensus | read |
| `brasilApi.R13` | `code` is trimmed and the dots are removed. Exactly 8 ASCII digits must remain (C-NORM-4), written `8471.30.12` or `84713012`. Any other value raises `invalid_argument` (field `code`) before any request. The function makes a GET to `{baseUrl}/api/ncm/v1/{code}`. A 404 reply (`NCM_CODE_NOT_FOUND`) gives `none` (C-NULL-1). | ncm | convention, C-NORM-3 / C-NORM-4 | convention | - |
| `brasilApi.R14` | A 200 reply becomes `NcmCode`: `code` (`codigo`, without the dots, 8 digits), `description` (`descricao`, as the service sends it, with HTML markup when there is any), `startDate` (`data_inicio`) and `endDate` (`data_fim`, `9999-12-31` when there is no end). The act fields (`tipo_ato`, `numero_ato`, `ano_ato`) are not part of the record. | ncm | `brasilapi`, fixtures ncm-84713012 and ncm-inexistente (live replies, 2026-12-22) | consensus | read |
| `brasilApi.R15` | `pixParticipants` makes a GET to `{baseUrl}/api/pix/v1/participants`. The reply is a list. Each item becomes `PixParticipant`: `ispb` (`ispb`), `name` (`nome`), `shortName` (`nome_reduzido`), `modality` (`modalidade_participacao`), `participationType` (`tipo_participacao`) and `startedOn` (`inicio_operacao`, ISO date or null). The list is sorted by `ispb` (C-NULL-2). | pixParticipants | `brasilapi`, fixture participantes-trecho-synthetic (slice of the live reply, 2026-12-22) | consensus | read |
| `brasilApi.R16` | `domain` is trimmed and lower-cased in ASCII. It has one or more labels (ASCII letters, digits and hyphens, no hyphen at the start or end of a label) and ends in `.br`, with at most 253 characters. Any other value raises `invalid_argument` (field `domain`) before any request. The function makes a GET to `{baseUrl}/api/registrobr/v1/{domain}`. It is an availability lookup, not RDAP (DEC-66). | registroBrAvailability | convention, see statement | convention | - |
| `brasilApi.R17` | A 200 reply becomes `DomainAvailability`: `domain` (`fqdn`) and `available`. `available` is `true` when `status` is `AVAILABLE`, and `false` when it is `REGISTERED` or `UNAVAILABLE`. Any other `status` gives `upstream` (body outside the shape). The function never gives `none`: it always answers. | registroBrAvailability | `brasilapi`, fixtures registrobr-disponivel, registrobr-registrado, registrobr-reservado (live replies, 2026-12-22) | consensus | read |
| `brasilApi.R18` | `rates` makes a GET to `{baseUrl}/api/taxas/v1`. The reply is a list of `{nome, valor}`. Each item becomes `Rate`: `name` (`nome`) and `value` (`valor`, as `decimal`: the JSON number in its short decimal form, with no exponent; `13.75` becomes `"13.75"`). A `valor` with an exponent, or one that is not a number, is a body outside the shape (`upstream`). The list is sorted by `name`, in text order. | rates | `brasilapi`, fixture taxas (live reply, 2026-12-22) | consensus | read |
| `brasilApi.R19` | `cityId` is a whole number from 1 to 2^53 - 1 (9007199254740991). Zero, a negative number, a non-integer or a number above 2^53 - 1 raises `invalid_argument` (field `cityId`) before any request. The function makes a GET to `{baseUrl}/api/cptec/v1/clima/previsao/{cityId}`. A 404 reply (`CITY_NOT_FOUND`) gives `none` (C-NULL-1). | cptec | convention, see statement | convention | - |
| `brasilApi.R20` | A 200 reply becomes `CptecForecast`: `city` (`cidade`), `state` (`estado`), `updatedOn` (`atualizado_em`, ISO date) and `days` (`clima`, in the order of the reply). Each day becomes `CptecDay`: `date` (`data`), `condition` (`condicao_desc`), `min` and `max` (integers, or null). The fields `condicao` and `indice_uv` are not part of the record. A 404 reply gives `none` (C-NULL-1), as the fixture `cptec-inexistente` shows. | cptec | `brasilapi`, fixtures cptec-previsao-244 and cptec-inexistente (live replies, 2026-12-22) | consensus | read |

## Edge cases

- `brasilApi.cnpj` with `00000000000100`: the service refuses the check digit (400), so `invalid_input` (R3).
- `brasilApi.cnpj` with letters (an alphanumeric CNPJ): `invalid_argument` before any request (R3).
- `brasilApi.ddd` with `00`: `invalid_input` (400 from the service, R6). With `1`: `invalid_argument` before any request (R6).
- `brasilApi.holidays` with 1899: `invalid_argument` before any request (R8). With 2199: accepted.
- `brasilApi.isbn` with `85-359-0277-5` (ISBN-10): the same reply as ISBN-13 `9788535902778` (R11, R12).
- `brasilApi.ncm` with `8471.30.12` and with `84713012`: the same lookup (R13).
- `brasilApi.registroBrAvailability` with `GOOGLE.com.br`: becomes `google.com.br` before the request (R16).
- `brasilApi.cptec` with 0: `invalid_argument` before any request (R19).
- An empty list of banks, brands or rates is an empty list, not an error (C-NULL-2).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `00.344.163/0001-91` | cnpj | `CnpjInfo` with `legalName` `EMPRESA EXEMPLO SA` | R3, R4 | secondary | fixture `cnpj-banco-do-brasil` (recorded, then edited) |
| `85-359-0277-5` | isbn | `IsbnBook` with `isbn` `9788535902778` | R11, R12 | secondary | fixture `isbn-8535902775` (live) |
| `11` | ddd | `DddInfo` with `state` `SP` | R6, R7 | secondary | fixture `ddd-11` (live) |
| `2026` | holidays | 9 national holidays, by date | R8, R9 | secondary | fixture `feriados-2026` (live) |
| `85176231` | ncm | `none` | R13 | secondary | fixture `ncm-inexistente` (live, 404) |
| `exemplo.com.br` | registroBrAvailability | `available` false (UNAVAILABLE) | R17 | secondary | fixture `registrobr-reservado` (live) |
| `244` | cptec | `CptecForecast` for São Paulo | R19, R20 | secondary | fixture `cptec-previsao-244` (live) |

## Open points

1. **404 for CNPJ and ISBN.** No 404 was recorded for a well-formed CNPJ or ISBN with no record. Until then a 404 gives `not_found` (R4, R12). Question: does the service answer `none` there, or does it send a 404 of its own?
2. **FIPE price.** The price lookup (`/api/fipe/preco/v1/{code}`) answered 500 on every recording try (2026-12-22). The `fipe` function lists only the brands (R10, DEC-161). Question: record the price lookup when the service is back?
3. **Other Registro.br statuses.** Only `AVAILABLE`, `REGISTERED` and `UNAVAILABLE` were seen (R17). Any other status gives `upstream` until it is seen.
4. **Order of the area code cities.** The list keeps the order of the reply (R7). The service does not say the order. Question: sort by text?
5. **Community service.** BrasilAPI is in beta and its routes may change. Each fixture carries its recording date. A changed route gets a new fixture, not an edit.
