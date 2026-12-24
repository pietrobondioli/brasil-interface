# BrasilAPI (`brasilApi`)

> Catálogo (gerado, não editar): família `apis` · `brasilApi.cnpj` (consensus, read), `brasilApi.banks` (consensus, read), `brasilApi.ddd` (consensus, read), `brasilApi.holidays` (consensus, read), `brasilApi.fipe` (consensus, read), `brasilApi.isbn` (consensus, read), `brasilApi.ncm` (consensus, read), `brasilApi.pixParticipants` (consensus, read), `brasilApi.registroBrAvailability` (consensus, read), `brasilApi.rates` (consensus, read), `brasilApi.cptec` (consensus, read)

> O texto em PT-BR é o normativo (C-DOC-1). Este arquivo tem os mesmos ids de regra.

## O que é

BrasilAPI é um serviço comunitário que junta dados públicos brasileiros numa API só. Esta família é o cliente de rede dele (`apis`). Cada função chama um endereço da BrasilAPI e devolve um registro ou uma lista. Não há chave.

A BrasilAPI é a fonte do formato das respostas desta família (DEC-157). Ela não é fonte de regra jurídica: nenhuma regra desta família diz o que a lei manda, e a BrasilAPI não é citada para regra de CEP ou de documento (DEC-53).

## Fontes

| Id | Fonte | Nível | Localizador | Status | Notas |
|---|---|---|---|---|---|
| `brasilapi` | BrasilAPI | 2 | Respostas ao vivo de 2026-12-22, gravadas em `spec/domains/brasilApi/fixtures` | read | Serviço comunitário, em beta, sem SLA. Respostas 404 podem misturar "não existe" e "serviço fora" (ver `cep` R20). O FIPE respondeu 500 na gravação. |

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros |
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

Todas as funções são de rede (C-NET-1): em TS e Dart são assíncronas, em Python, Java, PHP, Go, Ruby e Rust são síncronas, em C# recebem o sufixo `Async`, e em Elixir é uma chamada comum. Cada cliente aceita `baseUrl`, `timeout` (10 s), `userAgent` e nenhuma chave (C-NET-2).

## Normalização

Os identificadores passam pela normalização do C-NORM-1 ao C-NORM-8 antes de qualquer requisição. Um valor com mais de 256 code points, contados antes do `trim`, lança `invalid_argument` (campo do argumento) antes de qualquer requisição, com a regra desse argumento (R3, R6, R11, R13, R16), e não a R1, que é das opções do cliente. Isso vale para `cnpj`, `ddd`, `isbn`, `ncm` e `registroBrAvailability`. Depois, cada função tem a sua regra (R3, R6, R8, R11, R13, R16, R19).

## Regras

| Id da regra | Enunciado | Aplica-se a | Fonte (id + localizador) | Proveniência | Status |
|---|---|---|---|---|---|
| `brasilApi.R1` | Opções do cliente (C-NET-2): `baseUrl` (padrão `https://brasilapi.com.br`), `timeout` (padrão 10 s), `userAgent` (padrão `brasil-interface/<versão>`). Não há chave. Opção desconhecida, `timeout` de 0 ou menos, `baseUrl` que não é uma URL `http` ou `https` absoluta ou tem um caractere fora de U+0021 a U+007E, um `?`, um `#` ou uma porta fora de 1 a 65535, ou `userAgent` vazio, só com espaços ou fora do ASCII imprimível, gera `invalid_argument` (C-OPT-1, C-NET-2). Uma `/` no fim de `baseUrl` é retirada (C-NET-2). | all | convention, C-OPT-1 / C-NET-2 | convention | - |
| `brasilApi.R2` | Erros de rede (C-ERR-2) e novas tentativas (C-NET-3, C-NET-6). Uma resposta 404 dá `not_found`, salvo onde a regra da função diz `none`. Uma resposta 400 dá `invalid_input` onde a regra da função diz (R3, R6, R11: o serviço recusa um identificador que a biblioteca não consegue conferir), e `upstream` no resto. A busca de CEP é conferida antes da requisição (cep.R9), então um 400 de `/api/cep/v2/{cep}` é `upstream` (cep.R12). Uma resposta 429 dá `rate_limited`, com `retryAfter` em segundos quando o cabeçalho `Retry-After` vem. Uma resposta 3xx dá `upstream`, sem seguir o redirecionamento. Um 5xx sem tipo próprio dá `upstream`, e um corpo fora do formato da regra da função também. As requisições GET são repetidas no máximo 2 vezes, só em `network`, `timeout`, 502, 503 e 504, esperando 1 s e depois 2 s. | all | convention, C-ERR-2 / C-NET-3 | convention | - |
| `brasilApi.R3` | `cnpj` é aparado, e os separadores `.`, `/`, `-` e os espaços saem (C-NORM-3). Sobram exatamente 14 dígitos ASCII (C-NORM-4). Letras são recusadas, porque esta rota aceita só a forma numérica: um CNPJ alfanumérico gera `invalid_argument` (campo `cnpj`) antes de qualquer requisição. Depois a função faz GET em `{baseUrl}/api/cnpj/v1/{cnpj}`. Se o serviço recusa o número (dígito verificador errado, resposta 400), a função dá `invalid_input`. A biblioteca não checa o dígito verificador por conta própria (C-SIG-2). | cnpj | convention, C-NORM-3 / C-NORM-4 | convention | - |
| `brasilApi.R4` | Resposta 200 de `/api/cnpj/v1/{cnpj}` vira `CnpjInfo`: `cnpj` (`cnpj`), `legalName` (`razao_social`), `tradeName` (`nome_fantasia`, texto vazio quando não há), `status` (`descricao_situacao_cadastral`), `openedOn` (`data_inicio_atividade`, data ISO ou nulo), `city` (`municipio`), `uf` (`uf`) e `zipCode` (`cep`, 8 dígitos). Não há `none`: um CNPJ sem registro, se o serviço der 404, é `not_found` (não confirmado, ver Pontos em aberto). | cnpj | `brasilapi`, fixture cnpj-banco-do-brasil (live reply, 2026-12-22) | consensus | read |
| `brasilApi.R5` | `banks` faz GET em `{baseUrl}/api/banks/v1`. Cada item da lista vira `Bank`: `ispb` (`ispb`), `name` (`name`), `code` (`code`, inteiro, ou nulo para instituição sem código COMPE) e `fullName` (`fullName`). A lista sai ordenada por `ispb`, em ordem de texto (C-NULL-2). Lista vazia é lista vazia. | banks | `brasilapi`, fixture bancos-trecho-synthetic (slice of the live reply, 2026-12-22) | consensus | read |
| `brasilApi.R6` | `ddd` é aparado e tem exatamente 2 dígitos ASCII (C-NORM-4). Outro valor gera `invalid_argument` (campo `ddd`) antes de qualquer requisição. Dois dígitos que o serviço recusa (`00`, resposta 400) geram `invalid_input`. A função faz GET em `{baseUrl}/api/ddd/v1/{ddd}`. | ddd | convention, C-NORM-3 / C-NORM-4 | convention | - |
| `brasilApi.R7` | Resposta 200 vira `DddInfo`: `state` (campo `state`, a UF) e `cities` (campo `cities`, lista de nomes na ordem da resposta). Resposta 404 (`DDD_NOT_FOUND`) dá `none` (C-NULL-1): o serviço diz que o DDD não existe. | ddd | `brasilapi`, fixtures ddd-11 and ddd-10-inexistente (live replies, 2026-12-22) | consensus | read |
| `brasilApi.R8` | `year` é um inteiro de 1900 a 2199, inclusive: é o intervalo que o serviço diz suportar. Outro valor gera `invalid_argument` (campo `year`) antes de qualquer requisição. A função faz GET em `{baseUrl}/api/feriados/v1/{year}`, com o ano sem zeros à esquerda. | holidays | convention, see statement | convention | - |
| `brasilApi.R9` | Resposta 200 é uma lista de feriados. Cada item vira `Holiday`: `date` (`date`, data ISO), `name` (`name`) e `category` (`type`, por exemplo `national`). O campo `weekday` não entra no registro. A lista sai ordenada por `date` e depois por `name` (C-NULL-2). | holidays | `brasilapi`, fixtures feriados-2026 and brasilapi-500-synthetic (live reply, 2026-12-22) | consensus | read |
| `brasilApi.R10` | `fipe` faz GET em `{baseUrl}/api/fipe/marcas/v1`. A resposta é uma lista de marcas `{nome, valor}`. Cada item vira `FipeBrand`: `code` (`valor`, texto) e `name` (`nome`). A lista sai ordenada por `code`, em ordem de texto. A consulta de preço por código FIPE não está especificada: a fonte respondeu 500 em todas as tentativas de gravação (DEC-161). | fipe | `brasilapi`, fixture fipe-marcas (live reply, 2026-12-22) | consensus | read |
| `brasilApi.R11` | `isbn` é aparado, e os espaços e os hifens saem. Sobram 10 caracteres (9 dígitos e um `X` ou `x` no fim, que vira `X`) ou 13 dígitos ASCII (C-NORM-4, C-NORM-5). Outro formato gera `invalid_argument` (campo `isbn`) antes de qualquer requisição. A função faz GET em `{baseUrl}/api/isbn/v1/{isbn}`. Um ISBN com dígito verificador errado (resposta 400) gera `invalid_input`. | isbn | convention, C-NORM-3 / C-NORM-4 | convention | - |
| `brasilApi.R12` | Resposta 200 vira `IsbnBook`: `isbn` (`isbn`, sempre 13 dígitos na resposta), `title` (`title`), `subtitle` (`subtitle`, texto ou nulo), `authors` (`authors`, lista de textos), `publisher` (`publisher`, texto ou nulo) e `year` (`year`, inteiro ou nulo). Os outros campos da resposta não entram no registro. Resposta 404 dá `not_found` (não confirmado, ver Pontos em aberto). | isbn | `brasilapi`, fixtures isbn-9788535902778, isbn-8535902775 (live replies, 2026-12-22) | consensus | read |
| `brasilApi.R13` | `code` é aparado e os pontos saem. Sobram exatamente 8 dígitos ASCII (C-NORM-4), escritos `8471.30.12` ou `84713012`. Outro valor gera `invalid_argument` (campo `code`) antes de qualquer requisição. A função faz GET em `{baseUrl}/api/ncm/v1/{code}`. Uma resposta 404 (`NCM_CODE_NOT_FOUND`) dá `none` (C-NULL-1). | ncm | convention, C-NORM-3 / C-NORM-4 | convention | - |
| `brasilApi.R14` | Resposta 200 vira `NcmCode`: `code` (`codigo`, sem os pontos, 8 dígitos), `description` (`descricao`, como o serviço envia, com marcas HTML quando há), `startDate` (`data_inicio`) e `endDate` (`data_fim`, `9999-12-31` quando não há fim). Os campos de ato (`tipo_ato`, `numero_ato`, `ano_ato`) não entram no registro. | ncm | `brasilapi`, fixtures ncm-84713012 and ncm-inexistente (live replies, 2026-12-22) | consensus | read |
| `brasilApi.R15` | `pixParticipants` faz GET em `{baseUrl}/api/pix/v1/participants`. A resposta é uma lista. Cada item vira `PixParticipant`: `ispb` (`ispb`), `name` (`nome`), `shortName` (`nome_reduzido`), `modality` (`modalidade_participacao`), `participationType` (`tipo_participacao`) e `startedOn` (`inicio_operacao`, data ISO ou nulo). A lista sai ordenada por `ispb` (C-NULL-2). | pixParticipants | `brasilapi`, fixture participantes-trecho-synthetic (slice of the live reply, 2026-12-22) | consensus | read |
| `brasilApi.R16` | `domain` é aparado e passa para minúsculas ASCII. Deve ter um ou mais rótulos (letras ASCII, dígitos e hífens, sem hífen no início ou no fim de um rótulo) e terminar em `.br`, com no máximo 253 caracteres. Outro valor gera `invalid_argument` (campo `domain`) antes de qualquer requisição. A função faz GET em `{baseUrl}/api/registrobr/v1/{domain}`. É uma consulta de disponibilidade, não RDAP (DEC-66). | registroBrAvailability | convention, see statement | convention | - |
| `brasilApi.R17` | Resposta 200 vira `DomainAvailability`: `domain` (`fqdn`) e `available`. `available` é `true` quando `status` é `AVAILABLE`, e `false` quando é `REGISTERED` ou `UNAVAILABLE`. Outro `status` gera `upstream` (corpo fora do formato). A função não dá `none`: sempre responde. | registroBrAvailability | `brasilapi`, fixtures registrobr-disponivel, registrobr-registrado, registrobr-reservado (live replies, 2026-12-22) | consensus | read |
| `brasilApi.R18` | `rates` faz GET em `{baseUrl}/api/taxas/v1`. A resposta é uma lista de `{nome, valor}`. Cada item vira `Rate`: `name` (`nome`) e `value` (`valor`, como `decimal`: o número JSON na forma decimal curta, sem expoente; `13.75` vira `"13.75"`). Um `valor` com expoente, ou que não é número, é corpo fora do formato (`upstream`). A lista sai ordenada por `name`, em ordem de texto. | rates | `brasilapi`, fixture taxas (live reply, 2026-12-22) | consensus | read |
| `brasilApi.R19` | `cityId` é um inteiro de 1 a 2^53 - 1 (9007199254740991). Zero, negativo, não inteiro ou acima de 2^53 - 1 gera `invalid_argument` (campo `cityId`) antes de qualquer requisição. A função faz GET em `{baseUrl}/api/cptec/v1/clima/previsao/{cityId}`. Uma resposta 404 (`CITY_NOT_FOUND`) dá `none` (C-NULL-1). | cptec | convention, see statement | convention | - |
| `brasilApi.R20` | Resposta 200 vira `CptecForecast`: `city` (`cidade`), `state` (`estado`), `updatedOn` (`atualizado_em`, data ISO) e `days` (`clima`, na ordem da resposta). Cada dia vira `CptecDay`: `date` (`data`), `condition` (`condicao_desc`), `min` e `max` (inteiros, ou nulos). Os campos `condicao` e `indice_uv` não entram no registro. Uma resposta 404 dá `none` (C-NULL-1), como mostra a fixture `cptec-inexistente`. | cptec | `brasilapi`, fixtures cptec-previsao-244 and cptec-inexistente (live replies, 2026-12-22) | consensus | read |

## Casos de borda

- `brasilApi.cnpj` com `00000000000100`: o serviço recusa o dígito verificador (400), então `invalid_input` (R3).
- `brasilApi.cnpj` com letras (CNPJ alfanumérico): `invalid_argument` antes da requisição (R3).
- `brasilApi.ddd` com `00`: `invalid_input` (400 do serviço, R6). Com `1`: `invalid_argument` antes da requisição (R6).
- `brasilApi.holidays` com 1899: `invalid_argument` antes da requisição (R8). Com 2199: aceito.
- `brasilApi.isbn` com `85-359-0277-5` (ISBN-10): a mesma resposta que o ISBN-13 `9788535902778` (R11, R12).
- `brasilApi.ncm` com `8471.30.12` e com `84713012`: a mesma consulta (R13).
- `brasilApi.registroBrAvailability` com `GOOGLE.com.br`: vira `google.com.br` antes da requisição (R16).
- `brasilApi.cptec` com 0: `invalid_argument` antes da requisição (R19).
- Uma lista vazia de bancos, de marcas ou de taxas é uma lista vazia, não erro (C-NULL-2).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo da fonte do caso | Fonte |
|---|---|---|---|---|---|
| `00.344.163/0001-91` | cnpj | `CnpjInfo` com `legalName` `EMPRESA EXEMPLO SA` | R3, R4 | secondary | fixture `cnpj-banco-do-brasil` (recorded, then edited) |
| `85-359-0277-5` | isbn | `IsbnBook` com `isbn` `9788535902778` | R11, R12 | secondary | fixture `isbn-8535902775` (live) |
| `11` | ddd | `DddInfo` com `state` `SP` | R6, R7 | secondary | fixture `ddd-11` (live) |
| `2026` | holidays | 9 feriados nacionais, por data | R8, R9 | secondary | fixture `feriados-2026` (live) |
| `85176231` | ncm | `none` | R13 | secondary | fixture `ncm-inexistente` (live, 404) |
| `exemplo.com.br` | registroBrAvailability | `available` false (UNAVAILABLE) | R17 | secondary | fixture `registrobr-reservado` (live) |
| `244` | cptec | `CptecForecast` de São Paulo | R19, R20 | secondary | fixture `cptec-previsao-244` (live) |

## Pontos em aberto

1. **404 de CNPJ e de ISBN.** Nenhuma resposta 404 foi gravada para um CNPJ ou ISBN bem formado e sem cadastro. Até lá, o 404 vira `not_found` (R4, R12). Pergunta: o serviço responde `none` nesses casos, ou um 404 próprio?
2. **Preço FIPE.** A consulta de preço (`/api/fipe/preco/v1/{código}`) respondeu 500 em todas as tentativas de gravação (2026-12-22). A função `fipe` lista só as marcas (R10, DEC-161). Pergunta: gravar a consulta de preço quando o serviço voltar?
3. **Outros status do Registro.br.** Só `AVAILABLE`, `REGISTERED` e `UNAVAILABLE` foram vistos (R17). Outro status vira `upstream` até ser visto.
4. **Ordem das cidades do DDD.** A lista sai na ordem da resposta (R7). O serviço não diz a ordem. Pergunta: ordenar por texto?
5. **Serviço comunitário.** A BrasilAPI está em beta e pode mudar suas rotas. Cada fixture tem a data da gravação. Uma rota que muda gera um novo fixture, não uma edição.
