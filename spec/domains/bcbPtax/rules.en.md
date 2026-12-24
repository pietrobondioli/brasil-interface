# BCB PTAX (`bcbPtax`)

> Catalog (generated, do not edit): family `apis` · `bcbPtax.getRate` (consensus, unconfirmed)

## What it is

PTAX is the exchange rate the Banco Central calculates and publishes in bulletins. `getRate` reads one currency on one date through the BCB Olinda (OData) service: the closing rate (`Fechamento PTAX`). It is a network client (`apis`), no key (DEC-321, DEC-327).

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `bcb-olinda-ptax-metadata` | Olinda PTAX service metadata (OData $metadata) | 1 | https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/$metadata | read | Gives the function CotacaoMoedaDia with parameters moeda and dataCotacao, both Edm.String, and the Fechamento entity types (cotacaoCompra, cotacaoVenda, tipoBoletim). Fetched 2026-12-23. |
| `bcb-olinda-ptax-docs` | Olinda PTAX service documentation (template page) | 1 | https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/documentacao | read | The page is a client-side template with no values. It names the OData query options ($format, $select, $filter, $orderby, $skip, $top). It does not give the date form of the parameters, which is checked live (bcbPtax.R3). Fetched 2026-12-23. |

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `bcbPtax.getRate` | network (`apis`) | `(currency: string, date: date, options?) -> optional<record<PtaxRate>>` | `baseUrl`, `timeout`, `userAgent` (C-NET-2) | `invalid_argument`, `invalid_input`, `network`, `timeout`, `not_found`, `rate_limited`, `upstream` |

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `bcbPtax.R1` | `currency` is a string (C-NORM-1; any other value, or text with a lone surrogate, raises `invalid_input`). More than 256 code points (C-NORM-8) raises `invalid_argument` (field `currency`), like any other malformed `currency`. It is trimmed (C-NORM-2) and its ASCII letters are upper-cased (C-NORM-5). What is left must be exactly three ASCII letters `A` to `Z`, else `invalid_argument` (field `currency`) before any request. Any three letters are sent: the BCB decides which codes it publishes (R5). | getRate | C-NORM-1, C-NORM-2, C-NORM-5, C-ERR-2 | convention | n/a |
| `bcbPtax.R2` | `date` is an ISO date (C-SIG-10). A date that does not exist raises `invalid_input` (field `date`) before any request. There is no other range check: an old or future date is sent and gets no rate (R5). | getRate | C-SIG-10; C-NORM-4; C-ERR-2 | convention | n/a |
| `bcbPtax.R3` | `getRate` makes one GET to `{baseUrl}/olinda/servico/PTAX/versao/v1/odata/CotacaoMoedaDia(moeda=@moeda,dataCotacao=@dataCotacao)` with the query `?@moeda='{currency}'&@dataCotacao='{MM-dd-yyyy}'&$format=json`. The date is written month first, inside single quotes. Only ASCII letters and digits go in the URL, so nothing needs percent-encoding: the characters `(`, `)`, `=`, `@`, `'`, `,` and `$` are sent as they are. | getRate | `bcb-olinda-ptax-metadata` (parameters `moeda`, `dataCotacao`, Edm.String); `bcb-olinda-ptax-docs` (`$format`); date form checked live | convention | unconfirmed |
| `bcbPtax.R4` | A success reply is a JSON object with a `value` list. Each item has `tipoBoletim` (text), `cotacaoCompra` and `cotacaoVenda` (JSON numbers). The rate is the item whose `tipoBoletim` is `Fechamento PTAX`, the closing bulletin. If there are several, the one with the latest `dataHoraCotacao` wins (text, compared as text). `buy` is `cotacaoCompra` and `sell` is `cotacaoVenda`, both as `decimal` (the JSON number's text, with no trailing zeros in the fraction and no final point: `13.50` becomes `13.5` and `13.0` becomes `13`; an exponent is `upstream`, as in brasilApi.R18). `date` is the requested date and `currency` is the code after trim and upper case. | getRate | `bcb-olinda-ptax-metadata` (entity type TipoCotacaoMoeda); live reply, fixture `ptax-usd-2024-03-15` (2026-12-23) | consensus | unconfirmed |
| `bcbPtax.R5` | When the list has no closing bulletin (an empty list, or only intraday bulletins), `getRate` returns none (C-NULL-1). That happens on weekends, national holidays, days without publication, future dates, dates before the series and codes the BCB does not publish. Live check on 2026-12-23: 2024-03-16 (Saturday), 2024-12-25 (holiday), 2030-01-02 (future) and currency `XXX` all gave `{"value": []}` with HTTP 200. | getRate | live checks, fixtures `ptax-usd-2024-03-16`, `ptax-usd-2024-12-25`, `ptax-usd-2030-01-02`, `ptax-xxx-2024-03-15` (2026-12-23); C-NULL-1 | consensus | unconfirmed |
| `bcbPtax.R6` | Errors (C-ERR-2): a connection or DNS failure raises `network`; a timeout raises `timeout`; 429 raises `rate_limited` with `retryAfter` from the `Retry-After` header; 404 raises `not_found`; 5xx raises `upstream` (live check on 2026-12-23: a date in the wrong form returns 500 with a body that is not JSON, `Erro desconhecido`); any other status, 3xx included (C-NET-6), and a body outside the R4 shape raise `upstream`. | getRate | C-ERR-2; C-NET-6; live 500 for a wrong date form (2026-12-23) | convention | n/a |
| `bcbPtax.R7` | GET retries at most 2 times, only on `network`, `timeout`, 502, 503 and 504, waiting 1 s and then 2 s (C-NET-3). Options (C-NET-2, C-OPT-1): `baseUrl` (default `https://olinda.bcb.gov.br`), `timeout` (default 10 s) and `userAgent` (default `brasil-interface/<version>`). An unknown option or a bad value raises `invalid_argument` (field: the option name) before any request. | getRate | C-NET-2; C-NET-3; C-OPT-1 | convention | n/a |
| `bcbPtax.R8` | Check order (C-SIG-12): options first, then `currency`, then `date`. The first failure decides the error. A `currency` that is not a string raises `invalid_input`; a string of the wrong shape raises `invalid_argument`. | getRate | C-SIG-12; C-OPT-1 | convention | n/a |

## Edge cases

- Currency `usd` with spaces becomes `USD` (R1). `US` or `US D`: `invalid_argument`, no request.
- `\uFEFFUSD` and `\u001CUSD` are not trimmed (R1); `\u0085`, `\u00A0` and `\u3000` are (C-NORM-2).
- Date `２０２４-03-15` (full-width digits): `invalid_input` (C-NORM-4).
- Saturday, holiday, future date and code `XXX` give none (R5), and the request is still made.
- Order (R8): option `timeout: 0` with an invalid date gives `invalid_argument`, because options come first.

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `"USD", "2024-03-15"` | getRate | `{"date": "2024-03-15", "currency": "USD", "buy": "4.9931", "sell": "4.9937"}` | R3, R4 | derived | fixture `ptax-usd-2024-03-15` |
| `"usd", "2024-03-15"` | getRate | `{"date": "2024-03-15", "currency": "USD", "buy": "4.9931", "sell": "4.9937"}` | R1, R3, R4 | derived | fixture `ptax-usd-2024-03-15` |
| `"USD", "2024-03-16"` | getRate | none | R3, R5 | derived | fixture `ptax-usd-2024-03-16` |
| `"USD", "2024-12-25"` | getRate | none | R3, R5 | derived | fixture `ptax-usd-2024-12-25` |
| `"USD", "2030-01-02"` | getRate | none | R2, R5 | derived | fixture `ptax-usd-2030-01-02` |
| `"XXX", "2024-03-15"` | getRate | none | R1, R5 | derived | fixture `ptax-xxx-2024-03-15` |
| `null, "2024-03-15"` | getRate | error `invalid_input` | R1, R8 | convention | no request (empty fixture) |
| `840, "2024-03-15"` | getRate | error `invalid_input` | R1 | convention | no request (empty fixture) |
| `"US", "2024-03-15"` | getRate | error `invalid_argument` | R1 | convention | no request (empty fixture) |
| `"US D", "2024-03-15"` | getRate | error `invalid_argument` | R1 | convention | no request (empty fixture) |
| `"U\nSD", "2024-03-15"` | getRate | error `invalid_argument` | R1 | convention | no request (empty fixture) |
| `"USD\n", "2024-03-15"` | getRate | `{"date": "2024-03-15", "currency": "USD", "buy": "4.9931", "sell": "4.9937"}` | R1, R3, R4 | derived | fixture `ptax-usd-2024-03-15` |
| `"
 USD　", "2024-03-15"` | getRate | `{"date": "2024-03-15", "currency": "USD", "buy": "4.9931", "sell": "4.9937"}` | R1, R3, R4 | derived | fixture `ptax-usd-2024-03-15` |
| `"﻿USD", "2024-03-15"` | getRate | error `invalid_argument` | R1 | convention | no request (empty fixture) |
| `"\u001cUSD", "2024-03-15"` | getRate | error `invalid_argument` | R1 | convention | no request (empty fixture) |
| `"ÚSD", "2024-03-15"` | getRate | error `invalid_argument` | R1 | convention | no request (empty fixture) |
| `"USD", null` | getRate | error `invalid_input` | R2 | convention | no request (empty fixture) |
| `"USD", "2024-02-30"` | getRate | error `invalid_input` | R2 | convention | no request (empty fixture) |
| `"USD", "２０２４-03-15"` | getRate | error `invalid_input` | R2 | convention | no request (empty fixture) |
| `"US", "2024-02-30"` | getRate | error `invalid_argument` | R8 | convention | no request (empty fixture) |
| `"USD", "2024-03-15", options {"timeout": 0}` | getRate | error `invalid_argument` | R7, R8 | convention | no request (empty fixture) |
| `"USD", "2024-02-30", options {"timeout": 0}` | getRate | error `invalid_argument` | R7, R8 | convention | no request (empty fixture) |
| `"USD", "2024-03-15", options {"mode": "strict"}` | getRate | error `invalid_argument` | R7 | convention | no request (empty fixture) |
| `"USD", "2024-03-15"` | getRate | error `upstream` | R6 | convention | fixture `ptax-usd-500-sintetico` |

## Open points

1. The date form (`MM-dd-yyyy`) comes from a live check, not from an official text: the Olinda documentation page is a template with no values. R3 is where to change it.
2. There is no table of currency codes (DEC-322). A code the BCB does not publish gives none, the same as a date with no rate.
3. The case of repeated closing bulletins (R4, the latest wins) was not seen live: it is our rule.
