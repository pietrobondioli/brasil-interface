# BCB SGS (`bcbSgs`)

> Catálogo (gerado, não editar): família `apis` · `bcbSgs.getSeries` (consensus, unconfirmed), `bcbSgs.selic` (consensus, unconfirmed), `bcbSgs.ipca` (consensus, unconfirmed), `bcbSgs.cdi` (consensus, unconfirmed)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O SGS (Sistema Gerenciador de Séries Temporais) é a base do Banco Central do Brasil com séries econômicas: cada série tem um código numérico e uma lista de valores com data. A API REST devolve os valores de uma série entre duas datas. Este domínio cobre essa chamada (`getSeries`). A API não precisa de chave. É um cliente de rede do pacote `apis` (DEC-52, DEC-79).

A API tem um serviço SOAP/WSDL antigo, que termina em 15/01/2027, e uma API OData nova, aberta em 15/12/2026 (ver Pontos em aberto). A API REST não está sendo desativada, então este documento especifica a REST (DEC-67).

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `dr-parte` | Compilação secundária de pesquisa (dez. 2026), Parte E APIs públicas | 2 | Catálogo Técnico, linha BCB SGS; Diretrizes, item 3 | cited | Traz a URL REST, os filtros de data obrigatórios desde 26/03/2025 e a janela de 10 anos. Não traz a forma da resposta JSON, o comportamento do 404 nem as regras de nova tentativa. Sua nota sobre o lançamento da OData (15/12/2026) não é verificada aqui. |

Todas as fixtures em `fixtures/` foram gravadas ao vivo com curl em 2026-12-20, exceto `sgs-433-503-synthetic`, que é sintética.

O que as fontes **não** resolvem: nenhum texto de fonte que temos dá a forma JSON da resposta REST, o que a API responde para um intervalo sem valores, nem o que responde para uma série inexistente. Essas regras vêm de uma checagem ao vivo em 2026-12-20 (fixtures em `fixtures/`) e estão marcadas como `unconfirmed`. A documentação própria da API não está em `spec/evidence`, então ainda não pode ser citada (Pontos em aberto, 4).

## Funções

| Id da spec | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `bcbSgs.getSeries` | network (`apis`) | `(code: int, startDate: date, endDate: date, options?) -> list<SeriesPoint>`, onde `SeriesPoint = { date: date, value: decimal }` | `baseUrl`, `timeout`, `userAgent` (C-NET-2) | `invalid_argument`, `invalid_input`, `network`, `timeout`, `not_found`, `rate_limited`, `upstream` |
| `bcbSgs.selic` | network (`apis`) | `(startDate: date, endDate: date, options?) -> list<SeriesPoint>` | `baseUrl`, `timeout`, `userAgent` (C-NET-2) | `invalid_argument`, `invalid_input`, `network`, `timeout`, `not_found`, `rate_limited`, `upstream` |
| `bcbSgs.ipca` | network (`apis`) | `(startDate: date, endDate: date, options?) -> list<SeriesPoint>` | `baseUrl`, `timeout`, `userAgent` (C-NET-2) | `invalid_argument`, `invalid_input`, `network`, `timeout`, `not_found`, `rate_limited`, `upstream` |
| `bcbSgs.cdi` | network (`apis`) | `(startDate: date, endDate: date, options?) -> list<SeriesPoint>` | `baseUrl`, `timeout`, `userAgent` (C-NET-2) | `invalid_argument`, `invalid_input`, `network`, `timeout`, `not_found`, `rate_limited`, `upstream` |

`getSeries` devolve os pontos de uma série, em ordem crescente de data. Lista vazia quer dizer que não há valor no intervalo (R6). `value` é o texto decimal que vem da API, sem alteração (R5). `selic` é o R11 (série 11, a página do dataset dá a unidade). `ipca` é o R12 (série 433, variação mensal, `Var. % mensal`) e `cdi` é o R13 (série 12, `% a.d.`). A fonte oficial dos códigos e das unidades é o web service SGS do BCB (DEC-329).

## Normalização

Não há normalização de identificador. As entradas são checadas assim, antes de qualquer requisição:

- `code`: um inteiro de 1 a 2^53 - 1 (R1).
- `startDate` e `endDate`: datas ISO `AAAA-MM-DD` (C-SIG-10). Uma data que não é um dia real gera `invalid_input`. `startDate` depois de `endDate` gera `invalid_argument` (R2).
- As datas vão para a API como `dd/MM/aaaa`, as duas inclusivas (R4).
- C-NORM-1 a C-NORM-7 não se aplicam: `code` é um inteiro e as datas são checadas pelo C-SIG-10. O limite de tamanho (C-NORM-8) não muda nenhum resultado aqui.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `bcbSgs.R1` | O código da série é um inteiro de 1 a 2^53 - 1. Fora disso, gera `invalid_argument` antes de qualquer requisição | getSeries | C-ERR-2 (argumento inválido, checado antes da requisição) | convention | n/a |
| `bcbSgs.R2` | `startDate` e `endDate` são datas ISO (C-SIG-10). Uma data que não existe gera `invalid_input`. `startDate` depois de `endDate` gera `invalid_argument`. As duas checagens são feitas antes de qualquer requisição. `startDate` igual a `endDate` é válido (uma janela de um dia) | getSeries, selic, ipca, cdi | C-SIG-10; C-ERR-2 | convention | n/a |
| `bcbSgs.R3` | O intervalo é cortado em janelas consecutivas de no máximo 10 anos. A primeira janela começa em `startDate`. Cada janela seguinte começa no dia depois do fim da anterior. Uma janela termina no dia anterior ao mesmo dia dez anos depois (em 29 de fevereiro, o dia anterior a 1 de março), ou em `endDate`, o que vier primeiro. As janelas são pedidas em ordem de data, uma chamada para cada | getSeries, selic, ipca, cdi | `dr-parte`, Catálogo Técnico, linha BCB SGS (janela de 10 anos). O corte é escolha nossa (convention) | convention | cited |
| `bcbSgs.R4` | Cada janela é uma requisição GET a `{baseUrl}/dados/serie/bcdata.sgs.{code}/dados` com `formato=json`, `dataInicial=dd/MM/aaaa` e `dataFinal=dd/MM/aaaa`. As duas datas são enviadas e são inclusivas. As duas são obrigatórias desde 26/03/2025 | getSeries, selic, ipca, cdi | `dr-parte`, Catálogo Técnico, linha BCB SGS (REST, filtros de data obrigatórios desde 26/03/2025) | consensus | cited |
| `bcbSgs.R5` | A resposta de sucesso é uma lista JSON de objetos `{"data": "dd/MM/aaaa", "valor": "<decimal>"}`. Cada um vira `{date: <data ISO>, value: <valor sem alteração>}`. O valor continua texto decimal: sem conversão para float, sem arredondamento. `data` e `valor` são strings JSON: qualquer outro tipo é corpo fora do formato (R8). Os pontos ficam em ordem de data (C-NULL-2) | getSeries, selic, ipca, cdi | `dr-parte` (só o endpoint); forma da resposta: checagem ao vivo, fixture `sgs-433-2024-q1` (2026-12-20). Nenhum texto de fonte diz a forma | consensus | unconfirmed |
| `bcbSgs.R6` | Uma janela sem valores responde 404 com corpo JSON `{"erro": {...}}` (detalhe `Value(s) not found`). Só um objeto em `erro` conta: `{"erro": []}` não é essa resposta, e gera `not_found` (R7). Essa janela não dá pontos. Se nenhuma janela der pontos, o resultado é a lista vazia (C-NULL-2) | getSeries, selic, ipca, cdi | checagem ao vivo, fixture `sgs-433-sem-dados` (2026-12-20). Nenhum texto de fonte | convention | unconfirmed |
| `bcbSgs.R7` | Uma série que não existe responde 404 com corpo de texto `A serie nao existe!`. Esse 404 gera `not_found`. Qualquer outro 404 também gera `not_found` | getSeries, selic, ipca, cdi | checagem ao vivo, fixture `sgs-999999999` (2026-12-20). Nenhum texto de fonte | convention | unconfirmed |
| `bcbSgs.R8` | Erros (C-ERR-2): falha de conexão ou DNS gera `network`; tempo esgotado gera `timeout`; 429 gera `rate_limited`, com `retryAfter` do cabeçalho `Retry-After` (segundos ou data HTTP, dado em segundos); 5xx gera `upstream`; qualquer outro status, 3xx incluído (o cliente nunca segue redirecionamento, C-NET-6), e um corpo fora da forma de R5 (inclusive um `valor` que não é decimal), gera `upstream`. `auth` não se aplica: a API não usa chave | getSeries, selic, ipca, cdi | C-ERR-2; C-NET-3 | convention | n/a |
| `bcbSgs.R9` | GET tenta de novo no máximo 2 vezes, só em `network`, `timeout`, 502, 503 e 504, esperando 1 s antes da primeira nova tentativa e 2 s antes da segunda (C-NET-3). Depois disso o erro é o de R8. | getSeries, selic, ipca, cdi | C-NET-3 | convention | n/a |
| `bcbSgs.R10` | Opções do cliente (C-NET-2): `baseUrl` (padrão `https://api.bcb.gov.br`), `timeout` (padrão 10 s), `userAgent` (padrão `brasil-interface/<versão>`). Não há chave. Opção desconhecida, `timeout` de 0 ou menos, `baseUrl` que não é uma URL `http` ou `https` absoluta ou tem um caractere fora de U+0021 a U+007E, um `?`, um `#` ou uma porta fora de 1 a 65535, ou `userAgent` vazio, só com espaços ou fora do ASCII imprimível, gera `invalid_argument` (C-OPT-1, C-NET-2). Uma `/` no fim de `baseUrl` é retirada (C-NET-2) | getSeries, selic, ipca, cdi | C-NET-2; C-OPT-1 | convention | n/a |
| `bcbSgs.R11` | `selic` é `getSeries` com o código 11, com os mesmos argumentos, opções e checagens (R2 a R10). A série 11 é a taxa Selic: a taxa média ajustada das operações compromissadas lastreadas em títulos públicos federais. Ela é publicada em % a.d. (por dia): cada valor é a taxa de um dia, não uma taxa anual. | selic | `bcb-dados-abertos-selic-11` (dataset page of series 11, Portal de Dados Abertos), `bcb-sgs-soap-11` (getUltimoValorXML reply: NOME 'Taxa de juros - Selic', PERIODICIDADE D, UNIDADE '% a.d.') | consensus | read |
| `bcbSgs.R12` | `ipca` é `getSeries` com o código 433, com os mesmos argumentos, opções e checagens (R2 a R10). A série 433 é o IPCA. Cada valor é a variação do mês, em porcentagem (não é um índice nem uma taxa anual). O web service SGS do BCB dá o nome `Índice nacional de preços ao consumidor-amplo (IPCA)`, periodicidade M, unidade `Var. % mensal`. Fonte oficial: `bcb-sgs-soap-433` (pedido e resposta salvos em spec/evidence). | ipca | `bcb-sgs-soap-433` (getUltimoValorXML reply: NOME, PERIODICIDADE M, UNIDADE 'Var. % mensal') | consensus | read |
| `bcbSgs.R13` | `cdi` é `getSeries` com o código 12, com os mesmos argumentos, opções e checagens (R2 a R10). A série 12 é a taxa CDI. Cada valor é a taxa de um dia, em % a.d., não uma taxa anual. O web service SGS do BCB dá o nome `Taxa de juros - CDI`, periodicidade D, unidade `% a.d.`. Fonte oficial: `bcb-sgs-soap-12` (pedido e resposta salvos em spec/evidence). | cdi | `bcb-sgs-soap-12` (getUltimoValorXML reply: NOME 'Taxa de juros - CDI', PERIODICIDADE D, UNIDADE '% a.d.') | consensus | read |

Exemplo trabalhado de R3. Para `startDate` 2012-02-29 e `endDate` 2030-01-01, as janelas são 2012-02-29 a 2022-02-28, depois 2022-03-01 a 2030-01-01. A primeira janela termina no dia anterior a 1 de março de 2022 (o mesmo dia dez anos depois de 29 de fevereiro de 2012 não existe). Derivado de R3 (convention), não de uma fonte.

Exemplo trabalhado de R4. `getSeries(433, 2024-01-01, 2024-03-31)` faz uma chamada: `GET https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?formato=json&dataInicial=01/01/2024&dataFinal=31/03/2024`. A resposta (fixture `sgs-433-2024-q1`) é `[{"data":"01/01/2024","valor":"0.42"},{"data":"01/02/2024","valor":"0.83"},{"data":"01/03/2024","valor":"0.16"}]`, que R5 transforma em três pontos.

## Casos de borda

- Código `0`: `invalid_argument`, sem requisição (R1).
- Código `9007199254740992` (2^53): `invalid_argument`, sem requisição (R1).
- Código `0` com `startDate` `2024-02-30`: `invalid_argument`. O código é checado antes das datas (C-SIG-12).
- Código `999999999`: `not_found` (R7). O mesmo intervalo com o código `433` devolveria valores.
- `startDate` `2024-02-30`: `invalid_input`, sem requisição (R2).
- `startDate` `2024-03-31`, `endDate` `2024-01-01`: `invalid_argument`, sem requisição (R2).
- `startDate` igual a `endDate` (`2024-01-01` nos dois): uma chamada, um ponto `{2024-01-01, "0.42"}` (R2, R4, R5).
- Intervalo sem valores (`1900-01-01` a `1900-12-31`): 404 com o corpo JSON, então o resultado é `[]` (R6). Não é `not_found`.
- Intervalo de 12 anos (`2010-01-01` a `2021-12-31`): duas chamadas, `2010-01-01` a `2019-12-31` e `2020-01-01` a `2021-12-31`, juntadas nessa ordem (R3). 144 pontos.
- Intervalo de exatamente 10 anos (`2010-01-01` a `2019-12-31`): uma chamada, sem corte (R3).
- Intervalo de 10 anos e um dia (`2010-01-01` a `2020-01-01`): duas chamadas, a segunda com um dia (R3).
- 503 em todas as tentativas: três chamadas (a primeira e duas novas tentativas), depois `upstream` (R8, R9). A fixture `sgs-433-503-synthetic` é sintética: o status e o corpo foram escritos à mão, não gravados.
- 429 com `Retry-After: 30`: `rate_limited` com `retryAfter` 30 (R8). Sem fixture.
- Um `valor` que não é texto decimal (por exemplo `"n/d"`): `upstream` (R8). Não visto ao vivo: regra nossa.
- Opção desconhecida (`{ "mode": "strict" }`): `invalid_argument` (R10, C-OPT-1).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `433`, `2024-01-01`, `2024-03-31` | getSeries | `[{2024-01-01, "0.42"}, {2024-02-01, "0.83"}, {2024-03-01, "0.16"}]` | R4, R5 | derived | fixture `sgs-433-2024-q1`, gravada em 2026-12-20 |
| `433`, `2024-01-01`, `2024-01-01` | getSeries | `[{2024-01-01, "0.42"}]` | R2, R4, R5 | derived | fixture `sgs-433-um-dia`, gravada em 2026-12-20 |
| `433`, `1900-01-01`, `1900-12-31` | getSeries | `[]` | R4, R6 | convention | fixture `sgs-433-sem-dados`, gravada em 2026-12-20 |
| `999999999`, `2024-01-01`, `2024-03-31` | getSeries | erro `not_found` | R4, R7 | convention | fixture `sgs-999999999`, gravada em 2026-12-20 |
| `433`, `2010-01-01`, `2021-12-31` | getSeries | 144 pontos, de 2010-01-01 (`"0.75"`) a 2021-12-01 (`"0.73"`); duas chamadas | R3, R4, R5 | derived | fixture `sgs-433-2010-2021`, gravada em 2026-12-20 |
| `433`, `2024-01-01`, `2024-03-31`, três respostas 503 | getSeries | erro `upstream` | R8, R9 | convention | fixture `sgs-433-503-synthetic` (sintética) |
| `0`, `2024-01-01`, `2024-03-31` | getSeries | erro `invalid_argument`, sem requisição | R1 | convention | fixture `sem-requisicao` (lista vazia) |
| `433`, `2024-02-30`, `2024-03-31` | getSeries | erro `invalid_input`, sem requisição | R2 | convention | fixture `sem-requisicao` |
| `433`, `2024-03-31`, `2024-01-01` | getSeries | erro `invalid_argument`, sem requisição | R2 | convention | fixture `sem-requisicao` |
| `9007199254740992`, `2024-01-01`, `2024-03-31` | getSeries | erro `invalid_argument`, sem requisição | R1 | convention | fixture `sem-requisicao` |
| `0`, `2024-02-30`, `2024-03-31` | getSeries | erro `invalid_argument`, sem requisição | R1, R2 | convention | C-SIG-12 |
| `433`, `9995-01-01`, `9999-12-31` | getSeries | `[]`, uma chamada: a janela não passa do ano 9999 | R3, R6 | convention | fixture `sgs-433-fim-do-calendario`, gravada em 2026-12-20 |
| `433`, `2024-01-01`, `2024-01-01`, `timeout: 0` | getSeries | erro `invalid_argument`, sem requisição | R10 | convention | C-NET-2 |
| `433`, `2024-01-01`, `2024-01-01`, `baseUrl: api.bcb.gov.br` | getSeries | erro `invalid_argument`, sem requisição | R10 | convention | C-NET-2 |
| `433`, `2024-01-01`, `2024-01-01`, `baseUrl: https://api.bcb.gov.br/a b` | getSeries | erro `invalid_argument`, sem requisição | R10 | convention | C-NET-2 |
| `433`, `2024-01-01`, `2024-01-01`, `baseUrl: https://api.bcb.gov.br/` | getSeries | `[{2024-01-01, "0.42"}]` | R4, R10 | convention | fixture `sgs-433-um-dia`, C-NET-2 |

O exemplo de 144 pontos é um caso de fixture: a lista esperada são as duas respostas juntadas em ordem, ordenadas por data. O último valor é `"0.73"` em 2021-12-01 (fixture `sgs-433-2010-2021`, segunda resposta).

## Pontos em aberto

1. **Decisão pendente: OData ou REST (DEC-89).** A pesquisa (`dr-parte`) diz que o serviço SOAP/WSDL termina em 15/01/2027, que uma API OData nova abriu em 15/12/2026, e que a REST continua. A documentação OData (`www3.bcb.gov.br/sgspub/rest/odata-docs`) devolveu HTTP 403 no ambiente onde estas fixtures foram gravadas, então a OData não está verificada. Opções: (a) REST agora, OData depois de um teste ao vivo; (b) OData agora. **Recomendação: (a).** O DEC-67 já diz REST, com OData só depois de um teste ao vivo. Este documento especifica REST. Revisar quando uma resposta OData for gravada.
2. **Decisão pendente: tipo de `code` (DEC-89).** O C-NORM-1 diz que identificadores são texto, nunca inteiros. Este documento usa `code` como `int`, como a pista do catálogo indica. **Recomendação: manter `int`.** Um número de série não tem zero à esquerda, e o caminho da API recebe um número. Se o C-NORM-1 for lido de forma estrita, `code` vira um texto de dígitos sem zero à esquerda, e R1 muda junto.
3. **O limite de janela depende da série.** Em 2026-12-20, a série mensal 433 respondeu uma chamada para 1900-01-01 a 2030-12-31 (sem erro), então o limite de 10 anos não se aplicou a ela. A série diária 11 respondeu 406 com `"O sistema aceita uma janela de consulta de, no máximo, 10 anos em séries de periodicidade diária"` para 2010-01-01 a 2020-12-31. R3 continua cortando toda série, como o pedido pede. Cortar só as séries diárias pouparia chamadas, mas o cliente precisaria da periodicidade da série, que a API não devolve na resposta. **Recomendação: continuar cortando toda série.**
4. **Lacuna de fonte.** Nenhuma fonte em `sources.json` descreve a própria API REST do SGS (forma da resposta, casos de 404, novas tentativas). Id proposto: bcb-sgs-rest (não está em `sources.json`, então não vai entre crases), emissor BCB, Tier 1, URL `https://api.bcb.gov.br/dados/serie/`. Com um registro em evidence que guarde as respostas gravadas, R5 a R7 podem passar para `read`.
5. **Sinais do 404.** As duas formas de 404 (JSON `erro` para sem valores, texto para série inexistente) vêm de duas amostras cada. R6 se apoia no objeto JSON `erro`, e não no texto dele. Se a API mudar esses corpos, R6 e R7 precisam ser checados de novo.
6. **Outros códigos de série.** `selic` (11), `ipca` (433) e `cdi` (12) têm fonte oficial: o web service SGS do BCB (`getUltimoValorXML`) dá o nome, a periodicidade e a unidade de cada série (DEC-329). Pedido e resposta estão em spec/evidence (`bcb-sgs-soap-11`, `bcb-sgs-soap-12`, `bcb-sgs-soap-433`). Essa fonte é só evidência: os pacotes usam a API REST. O dataset da série 12 não está no portal de dados abertos (404), e os valores ao vivo de 11 e 12 são iguais de 2024-01-02 a 05, então é o nome que separa as duas séries.
7. **Não reproduzido.** Respostas 5xx e 429 não foram vistas ao vivo. A fixture 503 é sintética, e o 429 não tem fixture.
8. **Não visto ao vivo.** Um `valor` `null` ou `""` não foi visto. R8 trata qualquer valor que não é decimal como `upstream`, por leitura nossa.
