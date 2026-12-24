# CEST (`cest`)

> Catálogo (gerado, não editar): família `tax-and-classification-tables` · `cest.format` (official, read), `cest.get` (official, read), `cest.isValid` (official, read), `cest.parse` (official, read)

> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O CEST (Código Especificador da Substituição Tributária) tem 7 dígitos, escritos como `SS.III.SS`. Identifica um bem ou mercadoria no regime de substituição tributária do ICMS, pelo Convênio ICMS 142/2018. Os dois primeiros dígitos são o segmento (Anexo I), os três seguintes são o item dentro do segmento e os dois últimos são a especificação do item. Cada item liga-se a uma ou mais posições da NCM/SH.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `conv-icms-142-2018` | Convênio ICMS 142/2018 (CEST), texto consolidado do CONFAZ, lido em 22/12/2026 (`spec/evidence/conv-icms-142-2018.html`, sha256 `ae6540b1…`): cláusula sexta, inciso IV, e Anexos I a XXIX | 1 | Cláusula sexta, IV, alíneas a a c; Anexo I (segmentos, coluna CÓDIGO DO SEGMENTO); Anexos II a XXVII (itens com CEST, NCM e descrição); retificação do Anexo XXVII no Anexo XXIX | read | Traz o histórico de alterações em notas. Última alteração incluída: Convênio ICMS 107/26, com efeitos a partir de 01.11.26 (Anexo XX). Não modelado: exceções por estado (107/26, cláusula terceira: São Paulo, itens 46.0, 46.1, 47.0, 47.1 e 51.1). Licença: anexos de ato oficial, sem proteção de direito autoral (Lei 9.610/1998, art. 8, IV); o site do CONFAZ não declara licença. Crédito: CONFAZ e Convênio ICMS 142/2018 (DEC-156). |
| `conv-icms-166-2026` | Convênio ICMS 166/26 (DOU de 09.12.26), texto do CONFAZ lido em 22/12/2026 (`spec/evidence/conv-icms-166-2026.html`, sha256 `d7e38c48…`): cláusulas primeira e segunda, e o Anexo XIV inteiro | 1 | Cláusula primeira (Anexo XIV substituído); cláusula segunda (efeitos a partir de 01.01.2027) | read | Substitui o Anexo XIV de 142/2018 a partir de 01.01.2027. Não entra na tabela de 22/12/2026. As 18 linhas que entram e as 33 que saem estão em `spec/data/cest.changes.md`, na seção com efeito futuro. |

O Anexo I lista 25 códigos de segmento: 01 a 14, 16, 17, 19 a 26 e 28. A coluna ITEM do Anexo I é só um contador de linha. O código está na coluna CÓDIGO DO SEGMENTO. Não existem os segmentos 15, 18 e 27 no Anexo I.

Quais itens estão em vigor depois das notas de alteração é resolvido pela tabela `spec/data/cest.json`, montada por `spec/tools/cest_data.py` (regra R5). As linhas fora de vigor, revogadas e alteradas ficam em `spec/data/cest.changes.md`.

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `cest.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |
| `cest.format` | format | `(value: string) -> string` | nenhuma | `invalid_input` |
| `cest.parse` | parse | `(value: string) -> string` | nenhuma | `invalid_input` |
| `cest.get` | lookup | `(value: string) -> CestInfo \| none` | nenhuma | nenhum (retorna `none`) |

## Retorno de `get`

`cest.get` devolve `CestInfo` ou `none` (DEC-156). `CestInfo` é um registro com um só código:

- `cest`: o código canônico (`0100100`).
- `segment`: o nome do segmento no Anexo I (`spec/data/cestSegments.json`).
- `items`: os itens em vigor do código, em ordem numérica de anexo (V antes de IX, IX antes de X) e, dentro de cada anexo, em ordem numérica de item (1.0 antes de 10.0). Cada item tem `annex` (algarismos romanos, `II`), `item` (como consta no anexo, `1.0`; os itens `24.0` e `30.1` saem sem o ponto final que o anexo imprime, ver `spec/data/cest.changes.md`), `ncm` (lista de textos, regra R9) e `description`.

Um código em dois anexos devolve os dois itens, mesmo quando são iguais. Um código sem linha em vigor devolve `none`.

## Normalização

- Valem C-NORM-1, C-NORM-2, C-NORM-4 e C-NORM-7. C-NORM-5 não se aplica (só dígitos).
- Separadores (C-NORM-3): o ponto `.` e o espaço ASCII, em qualquer posição.
- Alfabeto: 7 dígitos ASCII. Posições 1 e 2, segmento; posições 3 a 5, item; posições 6 e 7, especificação.
- Forma canônica: `0100100`. Máscara de exibição: `01.001.00` (`SS.III.SS`).

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `cest.R1` | Depois da normalização, o valor tem 7 dígitos ASCII | all | `conv-icms-142-2018` (cláusula sexta, IV: "composto por 7 (sete) dígitos"); C-NORM-7 | official | read |
| `cest.R2` | Posições 1 e 2: segmento do bem. Posições 3 a 5: item do segmento. Posições 6 e 7: especificação do item | all | `conv-icms-142-2018` (cláusula sexta, IV, alíneas a a c) | official | read |
| `cest.R3` | Os separadores são o ponto e o espaço ASCII, em qualquer posição. Qualquer outro caractere torna o valor inválido | all | C-NORM-3 | convention | n/a |
| `cest.R4` | O segmento (posições 1 e 2) deve ser um dos 25 códigos da coluna CÓDIGO DO SEGMENTO do Anexo I (`spec/data/cestSegments.json`): 01 a 14, 16, 17, 19 a 26 e 28 | isValid, get | `conv-icms-142-2018` (Anexo I, coluna CÓDIGO DO SEGMENTO) | official | read |
| `cest.R5` | `isValid` é verdadeiro quando o código passa em R1, R2 e R4 e é um item vigente em `spec/data/cest.json` (CEST, ANEXO, ITEM, NCM, DESCRICAO) na data da tabela, que é a data de leitura da fonte (22/12/2026). Para outra data, a fonte precisa ser lida nessa data. Uma linha está vigente quando não é REVOGADO, não é texto anterior e, se tem nota, o período da nota inclui a data (início até a data; fim depois da data, se houver). Texto anterior são as notas "Redação original", "Redação anterior" e "sem efeitos", e as linhas em cor de texto superado sem nota. "Nova redação", "Redação dada", "Acrescido" e "Redação acrescida" valem quando o período inclui a data; a nota vence a cor. Revogado: uma linha com REVOGADO e nota que começa com "Revogado" está revogada. Não está em vigor, qualquer que seja a data ou outra nota. Retificação: as cinco linhas do Anexo XXIX com "onde se lê" e "leia-se" (2018) repetem os itens 6 e 7 do Anexo XXVII, substituídos pelas notas de 150/20, e ficam fora de vigor. Um leitor literal contaria quatro delas e somaria itens extras a `get` de 03.006.00 e 03.007.00 | isValid, get | `conv-icms-142-2018` (Anexos II a XXVII e suas notas de alteração; retificação do Anexo XXIX) | official | read |
| `cest.R6` | `get` devolve o registro do código, como em "Retorno de `get`": o código canônico, o nome do segmento (Anexo I, `spec/data/cestSegments.json`) e os itens vigentes do código, cada um com anexo, item, NCM (R9) e descrição. Devolve `none` quando o código não tem linha vigente (C-NULL-1) | get | `conv-icms-142-2018` (colunas de cada anexo: ITEM, CEST, NCM/SH, DESCRIÇÃO; Anexo I) | official | read |
| `cest.R7` | `format` devolve `SS.III.SS` a partir de um valor que satisfaz R1 e R3. Não confere R4 e R5 (C-SIG-2) | format | `conv-icms-142-2018` (forma `01.001.00` nos anexos); C-SIG-2 | official | read |
| `cest.R8` | `parse` devolve a forma canônica (7 dígitos) de um valor que satisfaz R1 e R3. Não confere R4 e R5 (C-SIG-2) | parse | C-NORM-6, C-SIG-2 | convention | n/a |
| `cest.R9` | Cada NCM é uma lista de textos como estão impressos na fonte. Uma entrada começa em um texto de três ou mais dígitos, ou em "Capítulo" ou "Capítulos"; os outros textos ficam na entrada anterior. A fonte põe algumas entradas juntas, sem espaço, em linhas como `22052208.90.00` (`2205` e `2208.90.00`, em duas quebras de parágrafo da fonte). Nessas linhas o build separa as entradas pelas quebras da fonte, e juntar a lista com espaços não dá a célula impressa. Nas outras linhas, juntar a lista com espaços dá a célula impressa. A checagem `check_glued` em `spec/tools/cest_data.py` para o build se um desses textos admite mais de um corte em entradas de quatro dígitos. Uma entrada pode ser um código completo, um prefixo (`4010.3`) ou um capítulo (`Capítulo 33`), e não é sempre uma NCM válida. A vírgula final impressa fica na entrada (`8704.31.30,`). Célula vazia dá lista vazia. Nada é completado, descartado ou corrigido | get | `conv-icms-142-2018` (colunas NCM/SH de cada anexo); `spec/tools/cest_data.py` | convention | n/a |

## Casos de borda

- `""` e `"   "`: `isValid` false; `format` e `parse` dão `invalid_input` (R1); `get` dá `none`. Convenção.
- `"01.001.00"`, `"0100100"` e `" 01 001 00 "`: válidos (R3). Os três dão a forma canônica `0100100`.
- `"01.001.0"` (6 dígitos): inválido (R1). Sem preenchimento.
- `"99.999.99"`: inválido (R4). O segmento 99 não consta do Anexo I.
- `"27.000.00"`: inválido (R4). O segmento 27 não consta do Anexo I.
- `"15.001.00"` e `"18.001.00"`: inválidos (R4). Os segmentos 15 e 18 não são códigos do Anexo I (ver as fontes acima).
- `"01.110.00"`: inválido (R5). O item 110.0 do Anexo II foi revogado pelo Convênio ICMS 165/19.
- `"01.001.0A"`: inválido (R1). Letra no lugar de dígito.
- `"０１.００１.００"` (dígitos de largura cheia): inválido (C-NORM-4).
- Valor com mais de 256 caracteres: `isValid` false sem mais trabalho (C-NORM-8).
- `get` de um código com linhas em dois anexos devolve os dois itens, na ordem dos anexos, mesmo quando iguais (`03.003.00`, anexos IV e XXVII).
- `"13.005.00"` (item 5.0 do Anexo XIV): vigente em 22/12/2026. Sai em 01.01.2027 pelo Convênio ICMS 166/26; ver `spec/data/cest.changes.md`.

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `01.001.00` | isValid | true | R1, R2, R4, R5 | official | `conv-icms-142-2018` (Anexo II, item 1.0, segmento 01 Autopeças) |
| `01.001.00` | get | `cest` `0100100`; `segment` `Autopeças`; um item: anexo `II`, item `1.0`, `ncm` `["3815.12.10", "3815.12.90"]`, descrição "Catalisadores em colmeia cerâmica ou metálica para conversão catalítica de gases de escape de veículos e outros catalisadores" | R6, R9 | official | `conv-icms-142-2018` (Anexo II, item 1.0) |
| `03.003.00` | get | `cest` `0300300`; dois itens, anexo `IV` e anexo `XXVII`, ambos item `3.0`, mesma `ncm` `["2201.10.00", "2201.90.00"]` e mesma descrição | R6, R9 | official | `conv-icms-142-2018` (Anexos IV e XXVII, item 3.0) |
| `01.110.00` | isValid | false | R5 | official | `conv-icms-142-2018` (Anexo II, item 110.0, revogado pelo Convênio ICMS 165/19) |
| `15.001.00` | isValid | false | R4 | official | `conv-icms-142-2018` (Anexo I: não há código 15) |
| `0100100` | format | `01.001.00` | R7 | derived | forma canônica de `01.001.00` |
| `0100100` | isValid | true | R3, R5 | derived | canônico de `01.001.00` |
| `99.999.99` | isValid | false | R4 | derived | segmento 99 não consta |
| `01.001.0` | parse | `invalid_input` | R1 | derived | 6 dígitos |
| `01.001.0A` | isValid | false | R1 | derived | letra |

Propriedades de ida e volta (C-SIG-3): para todo `x` em que `parse(x)` dá certo, `parse(format(x)) == parse(x)` e `isValid(format(x)) == isValid(x)`.
