# BCB Focus (`bcbFocus`)

> Catálogo (gerado, não editar): família `apis` · `bcbFocus.getExpectations` (consensus, unconfirmed)

## O que é

O Boletim Focus publica as expectativas de mercado. `getExpectations` lê todas as linhas anuais de um indicador (por exemplo `IPCA`) pelo serviço Olinda (OData) do BCB. É um cliente de rede (`apis`), sem chave (DEC-324, DEC-325, DEC-328).

## Fontes

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `bcb-olinda-expectativas-metadata` | Olinda Expectativas (Focus) service metadata (OData $metadata) | 1 | https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/$metadata | read | Gives the entity set ExpectativasMercadoAnuais with type ExpectativaMercadoAnual (Indicador, IndicadorDetalhe, Data, DataReferencia, Media, Mediana, DesvioPadrao, Minimo, Maximo, numeroRespondentes, baseCalculo). Fetched 2026-12-23. |
| `bcb-olinda-expectativas-docs` | Olinda Expectativas (Focus) service documentation (template page) | 1 | https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/documentacao | read | The page is a client-side template with no values, the same as the PTAX page. Fetched 2026-12-23. |

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `bcbFocus.getExpectations` | network (`apis`) | `(indicator: string, options?) -> list<Expectation>` | `baseUrl`, `timeout`, `userAgent` (C-NET-2) | `invalid_argument`, `invalid_input`, `network`, `timeout`, `not_found`, `rate_limited`, `upstream` |

## Regras

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `bcbFocus.R1` | `indicator` é um texto (C-NORM-1; outro valor, ou texto com surrogate isolado, gera `invalid_input`, campo `indicator`). Mais de 256 pontos de código no texto como veio, antes de tirar os espaços (C-NORM-8), gera `invalid_argument` (campo `indicator`). Tira os espaços das pontas (C-NORM-2). Vazio depois disso gera `invalid_argument` (campo `indicator`). Fora isso, o texto vai como está: sem troca de maiúsculas (C-NORM-5 não se aplica), e a comparação é exata. `IPCA` acha linhas; `ipca` não acha (checagem de 2026-12-23). | getExpectations | C-NORM-1, C-NORM-2, C-NORM-8, C-ERR-2; C-NORM-5 does not apply (no case in the names) | convention | n/a |
| `bcbFocus.R2` | `getExpectations` faz um GET a `{baseUrl}/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais` com a query `$filter=Indicador eq '<valor>'&$orderby=Data desc,DataReferencia desc&$format=json`. `<valor>` é o indicador com cada aspa simples dobrada (literal de texto OData), e depois codificado como valor de query (RFC 3986): letras e dígitos ASCII e `-._~` ficam; qualquer outro byte vira `%XX` dos bytes UTF-8, então o espaço vira `%20` e a aspa `%27`. Checagem de 2026-12-23: `IPCA''X` (aspa dobrada) volta lista vazia, sem erro. | getExpectations | `bcb-olinda-expectativas-metadata` (entity set and parameters); `bcb-olinda-expectativas-docs` (`$filter`, `$orderby`, `$format`); quote doubling checked live | convention | unconfirmed |
| `bcbFocus.R3` | A resposta de sucesso é um objeto JSON com a lista `value`. Cada item vira `Expectation`: `indicator` (`Indicador`, texto), `detail` (`IndicadorDetalhe`, texto ou none), `surveyDate` (`Data`, data ISO), `referenceYear` (`DataReferencia`, texto, o ano), `mean` (`Media`), `median` (`Mediana`), `standardDeviation` (`DesvioPadrao`), `min` (`Minimo`), `max` (`Maximo`) como `decimal` (o texto do número JSON, sem zeros à direita na parte decimal e sem ponto final: `13.50` vira `13.5` e `13.0` vira `13`; expoente gera `upstream`, como em brasilApi.R18); `respondents` (`numeroRespondentes`, contagem ou none) e `baseCount` (`baseCalculo`, contagem). Contagem é um número escrito como inteiro, com ou sem zeros depois do ponto (`118` e `118.0` valem 118), de 0 a 2^53 - 1 (9007199254740991). Outro valor (`118.5`, expoente como `1e2`, negativo, acima de 2^53 - 1) gera `upstream`. Campo ausente ou de tipo errado gera `upstream`. `min`, `max`, `detail` e `respondents` podem vir `null`, e aí o campo é none; ausente não é `null`. Checagem de 2026-12-23 no IPCA (49.112 linhas): `Minimo` e `Maximo` nulos em 1.322 linhas, `numeroRespondentes` nulo em 16.572, `IndicadorDetalhe` nulo em todas. Nenhuma contagem é negativa (`numeroRespondentes` de 1 a 160, `baseCalculo` de 0 a 1). | getExpectations | `bcb-olinda-expectativas-metadata` (types); nulls checked live on 2026-12-23, fixture `focus-ipca-recorte` (cut) | consensus | unconfirmed |
| `bcbFocus.R4` | A lista sai na ordem do serviço (`Data` decrescente, depois `DataReferencia` decrescente). A função faz uma única requisição e lê todas as linhas: não manda `$top` nem `$skip`, e o serviço não devolve link para a próxima página. O IPCA de 2026-12-23 veio com 49.112 linhas, cerca de 10,6 MB, abaixo do limite de 32 MiB (C-NET-3). Quem quer um ano só filtra a lista depois. | getExpectations | live check 2026-12-23 (49,112 rows, no next link); fixture `focus-ipca-recorte` | convention | unconfirmed |
| `bcbFocus.R5` | Um indicador sem linhas anuais, ou que o serviço não conhece, dá lista vazia (C-NULL-2). Checagem de 2026-12-23: `XYZ` deu `{"value": []}` com HTTP 200; `IPCA Administrados` deu 36.737 linhas. | getExpectations | C-NULL-2; live checks, fixtures `focus-xyz`, `focus-ipca-minusculo` | consensus | unconfirmed |
| `bcbFocus.R6` | Erros (C-ERR-2): falha de conexão ou DNS gera `network`; tempo esgotado gera `timeout`; 429 gera `rate_limited` com `retryAfter` do cabeçalho `Retry-After`; 404 gera `not_found`; 5xx e 400 geram `upstream` (checagem de 2026-12-23: um `$filter` mal formado volta 400 com `mensagem` em texto, e o cliente nunca manda um); qualquer outro status, 3xx incluído (C-NET-6), e um corpo fora da forma do R3 geram `upstream`. | getExpectations | C-ERR-2; C-NET-6; live 400 for a malformed filter (2026-12-23) | convention | n/a |
| `bcbFocus.R7` | GET tenta de novo no máximo 2 vezes, só em `network`, `timeout`, 502, 503 e 504, esperando 1 s e depois 2 s (C-NET-3). Opções (C-NET-2, C-OPT-1): `baseUrl` (padrão `https://olinda.bcb.gov.br`), `timeout` (padrão 10 s) e `userAgent` (padrão `brasil-interface/<version>`). Opção desconhecida ou valor ruim gera `invalid_argument` (campo com o nome da opção) antes de qualquer requisição. | getExpectations | C-NET-2; C-NET-3; C-OPT-1 | convention | n/a |
| `bcbFocus.R8` | Ordem de checagem (C-SIG-12): primeiro as opções, depois `indicator`. A primeira falha decide o erro. | getExpectations | C-SIG-12; C-OPT-1 | convention | n/a |

## Casos de borda

- `IPCA` acha linhas; `ipca` não acha (R1, DEC-325).
- `IPCA'X` vai como `IPCA''X` na query e volta lista vazia (R2).
- Indicador com 257 pontos de código: `invalid_argument` (C-NORM-8). Só espaços: `invalid_argument`.
- `IPCA` tem cerca de 49 mil linhas e ~10,6 MB, sem paginação (R4). O fixture guarda só as três primeiras linhas, marcadas como recorte.
- `IPCA Administrados` tem 36.737 linhas (checagem de 2026-12-23).

## Exemplos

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

## Pontos em aberto

1. A resposta do IPCA é grande (R4). Não há argumento de ano: quem quer um ano filtra depois (DEC-324). Se isso pesar, o próximo passo é um argumento de ano com `$filter`, em decisão separada.
2. Não há tabela de nomes de indicador (DEC-325). Os nomes conhecidos vêm do conjunto `DatasReferencia` e podem mudar.
3. O fixture de linhas reais é um recorte das três primeiras linhas do IPCA (2026-12-23), não uma resposta completa.
