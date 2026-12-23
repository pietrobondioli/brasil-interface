# BCB PTAX (`bcbPtax`)

> Catálogo (gerado, não editar): família `apis` · `bcbPtax.getRate` (consensus, unconfirmed)

## O que é

A PTAX é a taxa de câmbio que o Banco Central calcula e publica em boletins. `getRate` lê uma moeda em uma data, pelo serviço Olinda (OData) do BCB: a cotação de fechamento (`Fechamento PTAX`). É um cliente de rede (`apis`), sem chave (DEC-321, DEC-327).

## Fontes

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `bcb-olinda-ptax-metadata` | Olinda PTAX service metadata (OData $metadata) | 1 | https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/$metadata | read | Gives the function CotacaoMoedaDia with parameters moeda and dataCotacao, both Edm.String, and the Fechamento entity types (cotacaoCompra, cotacaoVenda, tipoBoletim). Fetched 2026-12-23. |
| `bcb-olinda-ptax-docs` | Olinda PTAX service documentation (template page) | 1 | https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/documentacao | read | The page is a client-side template with no values. It names the OData query options ($format, $select, $filter, $orderby, $skip, $top). It does not give the date form of the parameters, which is checked live (bcbPtax.R3). Fetched 2026-12-23. |

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `bcbPtax.getRate` | network (`apis`) | `(currency: string, date: date, options?) -> optional<record<PtaxRate>>` | `baseUrl`, `timeout`, `userAgent` (C-NET-2) | `invalid_argument`, `invalid_input`, `network`, `timeout`, `not_found`, `rate_limited`, `upstream` |

## Regras

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `bcbPtax.R1` | `currency` é um texto (C-NORM-1; outro valor, ou texto com surrogate isolado, gera `invalid_input`). Mais de 256 pontos de código (C-NORM-8) gera `invalid_argument` (campo `currency`), como qualquer `currency` malformado. Tira os espaços das pontas (C-NORM-2) e põe em maiúsculas as letras ASCII (C-NORM-5). O que sobra tem de ser exatamente três letras ASCII `A` a `Z`; senão gera `invalid_argument` (campo `currency`) antes de qualquer requisição. Qualquer código de três letras é enviado: quem decide quais códigos são publicados é o BCB (R5). | getRate | C-NORM-1, C-NORM-2, C-NORM-5, C-ERR-2 | convention | n/a |
| `bcbPtax.R2` | `date` é uma data ISO (C-SIG-10). Uma data que não existe gera `invalid_input` (campo `date`) antes de qualquer requisição. Não há outro limite de intervalo: uma data antiga ou futura é enviada e volta sem cotação (R5). | getRate | C-SIG-10; C-NORM-4; C-ERR-2 | convention | n/a |
| `bcbPtax.R3` | `getRate` faz um GET a `{baseUrl}/olinda/servico/PTAX/versao/v1/odata/CotacaoMoedaDia(moeda=@moeda,dataCotacao=@dataCotacao)` com a query `?@moeda='{currency}'&@dataCotacao='{MM-dd-yyyy}'&$format=json`. A data vai com o mês primeiro, entre aspas simples. Só letras e dígitos ASCII entram na URL, então nada precisa de percent-encoding: os caracteres `(`, `)`, `=`, `@`, `'`, `,` e `$` vão como estão. | getRate | `bcb-olinda-ptax-metadata` (parameters `moeda`, `dataCotacao`, Edm.String); `bcb-olinda-ptax-docs` (`$format`); date form checked live | convention | unconfirmed |
| `bcbPtax.R4` | A resposta de sucesso é um objeto JSON com a lista `value`. Cada item tem `tipoBoletim` (texto), `cotacaoCompra` e `cotacaoVenda` (números JSON). A cotação é o item com `tipoBoletim` igual a `Fechamento PTAX`, o boletim de fechamento. Se houver mais de um, vale o de `dataHoraCotacao` mais recente (texto comparado como texto). `buy` é `cotacaoCompra` e `sell` é `cotacaoVenda`, ambos como `decimal` (o texto do número JSON, sem zeros à direita na parte decimal e sem ponto final: `13.50` vira `13.5` e `13.0` vira `13`; expoente gera `upstream`, como em brasilApi.R18). `date` é a data pedida e `currency` é o código já sem espaços e em maiúsculas. | getRate | `bcb-olinda-ptax-metadata` (entity type TipoCotacaoMoeda); live reply, fixture `ptax-usd-2024-03-15` (2026-12-23) | consensus | unconfirmed |
| `bcbPtax.R5` | Quando a lista não tem boletim de fechamento (lista vazia, ou só boletins intradiários), `getRate` retorna none (C-NULL-1). Isso acontece em fim de semana, feriado nacional, dia sem publicação, data futura, data anterior à série e código que o BCB não publica. Checagem de 2026-12-23: 2024-03-16 (sábado), 2024-12-25 (feriado), 2030-01-02 (futura) e moeda `XXX` deram todos `{"value": []}` com HTTP 200. | getRate | live checks, fixtures `ptax-usd-2024-03-16`, `ptax-usd-2024-12-25`, `ptax-usd-2030-01-02`, `ptax-xxx-2024-03-15` (2026-12-23); C-NULL-1 | consensus | unconfirmed |
| `bcbPtax.R6` | Erros (C-ERR-2): falha de conexão ou DNS gera `network`; tempo esgotado gera `timeout`; 429 gera `rate_limited` com `retryAfter` do cabeçalho `Retry-After`; 404 gera `not_found`; 5xx gera `upstream` (checagem de 2026-12-23: data em forma errada volta 500 com corpo que não é JSON, `Erro desconhecido`); qualquer outro status, 3xx incluído (C-NET-6), e um corpo fora da forma do R4 geram `upstream`. | getRate | C-ERR-2; C-NET-6; live 500 for a wrong date form (2026-12-23) | convention | n/a |
| `bcbPtax.R7` | GET tenta de novo no máximo 2 vezes, só em `network`, `timeout`, 502, 503 e 504, esperando 1 s e depois 2 s (C-NET-3). Opções (C-NET-2, C-OPT-1): `baseUrl` (padrão `https://olinda.bcb.gov.br`), `timeout` (padrão 10 s) e `userAgent` (padrão `brasil-interface/<version>`). Opção desconhecida ou valor ruim gera `invalid_argument` (campo com o nome da opção) antes de qualquer requisição. | getRate | C-NET-2; C-NET-3; C-OPT-1 | convention | n/a |
| `bcbPtax.R8` | Ordem de checagem (C-SIG-12): primeiro as opções, depois `currency`, depois `date`. A primeira falha decide o erro. Um `currency` que não é texto gera `invalid_input`; um texto de forma errada gera `invalid_argument`. | getRate | C-SIG-12; C-OPT-1 | convention | n/a |

## Casos de borda

- Moeda `usd` com espaços: vira `USD` (R1). Moeda `US` ou `US D`: `invalid_argument`, sem requisição.
- `\uFEFFUSD` e `\u001CUSD` não são aparados (R1); `\u0085`, `\u00A0` e `\u3000` são (C-NORM-2).
- Data `２０２４-03-15` (dígitos de largura total): `invalid_input` (C-NORM-4).
- Sábado, feriado, data futura e código `XXX` dão none (R5), e a requisição é feita.
- Ordem (R8): opção `timeout: 0` com data inválida dá `invalid_argument`, porque as opções vêm antes.

## Exemplos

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

## Pontos em aberto

1. A forma da data (`MM-dd-yyyy`) vem de checagem ao vivo, não de texto oficial: a página de documentação do Olinda é um modelo sem valores. Quem muda isso é o R3.
2. Não há tabela de códigos de moeda (DEC-322). Um código que o BCB não publica volta none, como uma data sem cotação.
3. Há um caso de bulletins de fechamento repetidos (R4, o mais recente ganha) que não foi visto ao vivo: é regra nossa.
