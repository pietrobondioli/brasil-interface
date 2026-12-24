# Boleto (`boleto`)

> Catálogo (gerado, não editar): família `payments` · `boleto.format` (consensus, unconfirmed), `boleto.generate` (consensus, cited), `boleto.getInfo` (consensus, unconfirmed), `boleto.isValid` (consensus, unconfirmed), `boleto.parse` (consensus, read)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

Boleto é a cobrança impressa com código de barras. Há dois tipos, com regras de dígito verificador (DV) diferentes:

- **Boleto bancário**: código de barras de 44 dígitos e linha digitável (LD) de 47 dígitos. Cobrança de banco.
- **Boleto de arrecadação**: código de barras de 44 dígitos que começa com 8, e LD de 48 dígitos. Tributos e contas de concessionárias.

`isValid` confere forma e DVs. `parse` devolve o código de barras de 44 dígitos. `getInfo` lê os campos de um boleto válido (ver "Campos do retorno de getInfo"). Nenhuma função confere se o banco existe, se o valor é devido ou se a moeda é a esperada.

`format` (R24, R25) e `generate` (R26) são especificados aqui. Os dois saem dos layouts já descritos nas regras abaixo.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `dr-a14` | Compilação secundária de pesquisa (dez/2026), A14 boleto | 2 | Seção A14 | read | Fonte das fórmulas do fator e de alguns exemplos impressos (bancário e arrecadação). Usada onde os textos lidos não cobrem a regra (ciclo do fator). Conferimos a aritmética dos exemplos, não a proveniência. Nota 17 é `unknown_url`. |
| `bcb-cc-2926-2000` | Carta-Circular BCB 2.926/2000 | 1 | Texto lido: páginas 1 a 4 | read | Lida: fator "0000" = sem data (página 1, item 2); campos da LD e posições do código de barras (páginas 2 a 4); DAC módulo 11 com restos 0, 10 e 1 dando DAC 1 (página 4, nota 1). Data no texto: 24/07/2000. Não traz a data-base nem a fórmula do fator. Não sabemos se segue em vigor (a Res. 443 não a cita). |
| `res-bcb-443-2024` | Resolução BCB 443/2024 (de 12/12/2024) | 1 | Texto lido (JSON do normativo) | read | Lida: revoga as Circulares BCB 3.598/2012, 3.656/2013 e 3.956/2019 a partir de 03/02/2025. Não trata do fator nem dos DVs. |
| `febraban-fb-0061-2021` | Convenção da Cobrança FEBRABAN FB-0061/2021 | 2 | Anexo V, item 2.3.4: páginas 35 a 37 | read | Lida: campos da LD; DV módulo 10 (campos 1 a 3) e módulo 11 (campo 4); moeda 9 (real); Situação 2 com código 988, moeda 0 e ISPB no campo 5. O campo 5 manda o fator para o "anexo VI", mas o anexo VI do texto lido (página 38) trata de devoluções, não do fator. Entidade do setor, não governo. |
| `febraban-arrecadacao-v8` | Layout Padrão de Arrecadação/Recebimento FEBRABAN, versão 08 (vigência 01/06/2026) | 2 | Páginas 1 a 17 | read | Lida: produto 8, segmentos, identificadores 6 a 9, campos do código de barras, pesos e mapas dos DVs (módulo 10 e módulo 11) e os exemplos de cálculo (somas 139 e 705). O item 03 E diz "código de moeda" para escolher o módulo dos blocos; lemos isso como o identificador da posição 3. Entidade do setor, não governo. |
| `kmee-fator-2025` | Blog Kmee, "Mudança no fator de vencimento dos boletos a partir de 22/02/2025" | 2 | Texto lido | read | Lido: fator 9999 em 21/02/2025 e reinício em 1000 em 22/02/2025. Fonte secundária; só confirma a data do reinício. |

O que as fontes **não** resolvem:
- A fórmula do fator (data-base 07/10/1997 e ciclo de 9000 dias) não está em nenhum texto lido. Vem da compilação (`dr-a14`), e o blog Kmee confirma só as datas do reinício.
- As casas decimais do valor de arrecadação (R22).

A FEBRABAN é entidade do setor, não governo: a proveniência das regras de layout é `consensus` (DEC-21, DEC-51). As regras só da Carta-Circular e da Resolução que lemos, e que estão no texto, são `official`.

Não são fontes destas regras:
- Nota 24 da compilação (br-validators) como fonte do layout de arrecadação ou da Situação 2. A fonte é o texto lido de cada layout.
- Nota 17 da compilação (`unknown_url`) como fonte dos exemplos impressos. Os exemplos de `dr-a14` continuam `secondary` só porque a compilação os imprime.

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros | Doc |
|---|---|---|---|---|---|
| `boleto.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) | este documento |
| `boleto.format` | format | `(value: string) -> string` (código de barras de 44 dígitos para LD com máscara, R24, R25) | nenhuma | `invalid_input` (R24) |
| `boleto.parse` | parse | `(value: string) -> string` (código de barras canônico de 44 dígitos; só código de barras, DEC-47) | nenhuma | `invalid_input` | este documento (R15) |
| `boleto.generate` | generate | `(options?) -> string` | `formatted: bool = false` (R26) | `invalid_argument` (só opção inválida) |
| `boleto.getInfo` | inspect | `(value: string, options?) -> BoletoInfo` | `asOf` (data ISO, R23) | `invalid_input`, `invalid_check_digit`, `invalid_argument`, `unsupported` | este documento |

`isValid` está na core 40 da brazilian-utils (catálogo). `getInfo` aceita LD e código de barras, como `isValid` (C-SIG-6). `parse` aceita só o código de barras (DEC-47).

## Normalização

- Valem C-NORM-1, C-NORM-2, C-NORM-4, C-NORM-7 e C-NORM-8. C-NORM-5 não se aplica: não há letras.
- Separadores (C-NORM-3): `.`, `-` e espaço ASCII, em qualquer posição e quantidade. O `-` só aparece na LD de arrecadação, mas aceitamos em todas as formas (convenção, R2).
- Alfabeto: dígitos ASCII `0`-`9`.
- Tamanhos exatos depois da normalização: 44 (código de barras), 47 (LD bancária), 48 (LD de arrecadação). `isValid` e `getInfo` aceitam os três. `parse` aceita só 44 (R15).
- Forma canônica: código de barras de 44 dígitos (DEC-47).
- Máscaras de exibição, como o texto impresso (secundário):
  - LD bancária: `00190.00009 01234.567897 01234.567897 6 10000000012345`. Ponto depois do 5º dígito dos campos 1 a 3; espaço entre campos.
  - LD de arrecadação: `84670000001-7 43590024020-9 02405000243-5 84221010811-9`. Traço antes do DV de cada bloco; espaço entre blocos.

## Campos do retorno de getInfo

`getInfo` devolve um registro `BoletoInfo`. Campo sem valor para o tipo recebe `null`. Posições são do código de barras de 44 dígitos (uma LD é montada antes, A6 e A7).

| Campo | `bancario` | `arrecadacao` |
|---|---|---|
| `type` | `bancario` | `arrecadacao` |
| `bankCode` | posições 1 a 3 | `null` |
| `currency` | posição 4 (9 é real) | `null` |
| `dueDate` | fator (posições 6 a 9) pelas regras R13, R18 e R19; `null` se fator 0000 | `null` (não lemos a data que o campo livre pode trazer) |
| `amount` | posições 10 a 19, texto decimal com 2 casas; zeros dão `"0.00"` | posições 5 a 15 para identificador 6 e 8 (R22); `null` para 7 e 9 |
| `freeField` | posições 20 a 44 | posições 20 a 44 (24 a 44 no segmento 6) |
| `segment` | `null` | posição 2 |
| `valueType` | `null` | posição 3 (identificador, R8) |
| `reference` | `null` | posições 5 a 15 para identificador 7 e 9; `null` para 6 e 8 |
| `companyId` | `null` | posições 16 a 19 (16 a 23 no segmento 6, CNPJ numérico) |

Situação 2 (código de banco 988) dá `unsupported` em `getInfo` (R17, ponto 11).

## Regras

| Id da regra | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `boleto.R1` | Formas aceitas por `isValid`, depois da normalização: 44 dígitos (código de barras), 47 (LD bancária) ou 48 (LD de arrecadação). Qualquer outro tamanho: `false`. | isValid, parse | `febraban-fb-0061-2021` [page 36], campos 1 a 5 (47 dígitos); `febraban-arrecadacao-v8` [page 5], itens B e E (44 dados; 4 blocos de 11 + DV); `bcb-cc-2926-2000` [page 4], leiaute (posições 1 a 44) | consensus | read |
| `boleto.R2` | Os separadores `.`, `-` e espaço saem antes da validação, em qualquer posição e quantidade. Qualquer outro caractere, inclusive letra ou dígito não ASCII, torna o valor inválido. | isValid | convenção (C-NORM, DEC-47) | convention | n/a |
| `boleto.R3` | Primeiro dígito de um código de barras de 44 dígitos: 8 é arrecadação (R7 a R11); qualquer outro é bancário (R4 a R6). LD de 48 dígitos tem de começar com 8. LD de 47 dígitos que começa com 8 é `false`: nenhum código de barras bancário começa com 8 (ponto 3). Os demais LD de 47 dígitos são bancários. | isValid, getInfo | `febraban-arrecadacao-v8` [page 6], campo 1 (identificação do produto, constante 8); `febraban-fb-0061-2021` [page 36], LD de 47 dígitos (bancário); `bcb-cc-2926-2000` [page 4], leiaute bancário | consensus | read |
| `boleto.R4` | DAC bancário (posição 5 do código de barras): módulo 11 sobre as posições 1 a 4 e 6 a 44, pesos 2 a 9 cíclicos da direita para a esquerda. Resto 0, 1 ou 10 dá DAC 1; senão DAC = 11 - resto. Ver algoritmo A1 e mapa M11-B. | isValid | `bcb-cc-2926-2000` [page 4], nota 1 do leiaute ("módulo 11, de 2 a 9 ... restos 0, 10 ou 1"); `febraban-fb-0061-2021` [page 36], campo 4 (DV pelo módulo 11) | official | read |
| `boleto.R5` | DV de cada um dos campos 1, 2 e 3 da LD bancária: módulo 10, pesos 2 e 1 alternados da direita para a esquerda; produto maior que 9 soma os dígitos. Ver algoritmo A2 e mapa M10. | isValid | `febraban-fb-0061-2021` [page 36], campos 1 a 3 (DV pelo módulo 10); `febraban-arrecadacao-v8` [page 14], pesos 2 e 1 e soma dos dígitos (mesmo cálculo) | consensus | read |
| `boleto.R6` | LD bancária (47 dígitos). Campo 1 = posições 1 a 4 e 20 a 24 do código de barras, mais DV1. Campo 2 = posições 25 a 34, mais DV2. Campo 3 = posições 35 a 44, mais DV3. Campo 4 = posição 5 (DAC). Campo 5 = posições 6 a 19 (fator e valor). Para validar, monte o código de barras (A6) e confira R4; o campo 4 tem de ser o DAC. | isValid | `bcb-cc-2926-2000` [pages 2 and 3], campos 1 a 5 do leiaute; `febraban-fb-0061-2021` [page 36], campos 1 a 5 | official | read |
| `boleto.R7` | Código de barras de arrecadação (44 dígitos): posição 1 = 8 (identificação do produto); posição 2 = segmento; posição 3 = identificador do valor (R8); posição 4 = DV geral (R9); posições 5 a 15 = valor ou referência; posições 16 a 44 = empresa e campo livre (R21). | isValid | `febraban-arrecadacao-v8` [pages 5 a 8], itens 05 e 08 (posições 1 a 4) | consensus | read |
| `boleto.R8` | Identificador do valor (posição 3): 6 (valor efetivo em reais, DV módulo 10) e 7 (quantidade de moeda ou referência, DV módulo 10) usam módulo 10; 8 (valor efetivo em reais, DV módulo 11) e 9 (quantidade ou referência, DV módulo 11) usam módulo 11. Qualquer outro valor, inclusive 0 a 5: `false` (convenção, ponto 3). | isValid | `febraban-arrecadacao-v8` [page 7], identificador de valor efetivo ou referência (6, 7, 8 e 9) | consensus | read |
| `boleto.R9` | DV geral (posição 4), calculado sobre as 43 posições que não são a 4. Módulo 10 (identificador 6 e 7): algoritmo A3, mapa M10. Módulo 11 (identificador 8 e 9): algoritmo A4, mapa M11-A. Resto 0 ou 1 dá DV 0; resto 10 dá DV 1. Na LD de 48 dígitos, a mesma conta vale sobre o código de barras montado (A7). | isValid | `febraban-arrecadacao-v8` [pages 14 e 15], itens 07 e 08 (módulo 10, exemplo com soma 139); `febraban-arrecadacao-v8` [pages 16 e 17], itens 09 e 10 (módulo 11: "resto 0 ou 1 ... 0 ... resto 10 ... 1"; exemplo com soma 705) | consensus | read |
| `boleto.R10` | LD de arrecadação (48 dígitos): 4 blocos de 11 dígitos, cada um seguido de um DV. Bloco 1 = posições 1 a 11 do código de barras (inclui a posição 4), bloco 2 = 12 a 22, bloco 3 = 23 a 33, bloco 4 = 34 a 44. O DV de cada bloco usa o módulo do identificador (R8): 6 e 7 módulo 10; 8 e 9 módulo 11. Confira também R9 no código de barras montado (A7). | isValid | `febraban-arrecadacao-v8` [page 5], item E (campos de 11 posições + DV, módulo 10 ou 11 conforme o código de moeda); `dr-a14` seção A14, exemplos impressos das LDs de arrecadação | consensus | read |
| `boleto.R11` | Pesos dos DVs de arrecadação. DV geral (R9): pesos 2 e 1 (módulo 10) e 2 a 9 cíclicos da direita (módulo 11), como no layout. DV dos blocos (R10): os mesmos pesos e o mesmo mapa; o layout diz só "módulo 10 ou 11", e as quatro LDs impressas batem. Não confirmado: resto 10 nos blocos (sem exemplo impresso). | isValid | `febraban-arrecadacao-v8` [pages 14 e 16], pesos do DV geral; `dr-a14` seção A14, LDs impressas (8 blocos: 4 de módulo 10 e 4 de módulo 11); `febraban-arrecadacao-v8` [page 5], item E: pesos dos blocos não dados | consensus | unconfirmed |
| `boleto.R12` | `isValid` não confere: o fator de vencimento, a moeda (posição 4 do bancário), o código do banco, o segmento (posição 2 da arrecadação; o layout define 1 a 7 e 9), a identificação da empresa e a Situação (1 ou 2). Na Situação 2 (código de banco 988), os DVs valem do mesmo jeito. Ver pontos 9 e 11. | isValid | `febraban-fb-0061-2021` [pages 35 e 36], Situação 2: código 988, moeda 0, DVs dos campos 1 a 4 iguais | convention | read |
| `boleto.R13` | Fator de vencimento (só getInfo): dias desde 07/10/1997 até o vencimento; fator = ((dias - 1000) mod 9000) + 1000, entre 1000 e 9999. Fator 9999 em 21/02/2025; volta a 1000 em 22/02/2025. Origem: Carta-Circular BCB 2.926/2000 (o texto lido cria o campo, mas não traz a data-base nem a fórmula). Circular BCB 3.598/2012 revogada a partir de 03/02/2025 pela Resolução BCB 443/2024. Ver algoritmo A5. | getInfo | `dr-a14` seção A14, fórmula e exemplos (20/12/2026 → 1666; 20/01/2027 → 1697); `kmee-fator-2025` nota 5, data do reinício (22/02/2025); `bcb-cc-2926-2000` [page 3], campo 6 a 9 (fator) no leiaute; `res-bcb-443-2024` texto lido: revoga Circular 3.598/2012 a partir de 3/2/2025 | consensus | cited |
| `boleto.R14` | getInfo exige valor válido pelo `isValid` (C-SIG-6). Forma errada (tamanho, caractere, LD de 48 sem 8, identificador fora de 6 a 9, fator fora de 1000 a 9999 e 0000) dá `invalid_input`. DV errado dá `invalid_check_digit`. Situação 2 dá `unsupported` (R17). | getInfo | convenção (C-NORM, DEC-47) | convention | n/a |
| `boleto.R15` | `parse` aceita só o código de barras: 44 dígitos depois da normalização. LD de 47 ou 48 dígitos dá `invalid_input` (DEC-47). `parse` não confere DV (C-SIG-2). Ver ponto 1. | parse | convenção (C-NORM, DEC-47) | convention | n/a |
| `boleto.R16` | Campos do bancário (getInfo): banco = posições 1 a 3; moeda = posição 4 (9 é real); valor = posições 10 a 19, 10 dígitos em centavos, dado como texto decimal com 2 casas ('123.45'); zeros são '0.00' (sem valor no código de barras); campo livre = posições 20 a 44, como texto. | getInfo | `bcb-cc-2926-2000` [page 4], leiaute (posições 01-03, 04, 10-19 V99, 20-44); [page 3], zeros sem valor | official | read |
| `boleto.R17` | Situação 2 (código do banco 988, moeda 0, ISPB no campo 5 da LD): `getInfo` dá `unsupported`, porque a saída para essa situação não foi decidida (decisão pendente DEC-85). `isValid` aceita se os DVs conferem (R12). | getInfo | `febraban-fb-0061-2021` [pages 35 e 36], Situação 2 e campo 5 (ISPB com zeros à esquerda) | convention | read |
| `boleto.R18` | Fator 0000: o código de barras não tem data de vencimento. `dueDate` = `null`. `asOf` é validado, mas não muda o resultado. | getInfo | `bcb-cc-2926-2000` [page 1], item 2 ("0000" no fator = código de barras sem fator) | official | read |
| `boleto.R19` | Data do fator (getInfo, com `asOf` opcional). Um fator volta a cada 9000 dias. Com `asOf`: a data com esse fator no intervalo (asOf - 4500 dias, asOf + 4500 dias]. Sem `asOf`: a data com esse fator em [22/02/2025, 22/02/2025 + 9000 dias), o início do último ciclo citado. Se a data ficar fora dos anos 0001 a 9999, `invalid_argument`. Decisão pendente DEC-85. | getInfo | `dr-a14` seção A14, ciclo de 9000 dias e reinício de 22/02/2025 | convention | cited |
| `boleto.R20` | Fator entre 0001 e 0999: `invalid_input`. A fórmula de R13 só dá 1000 a 9999, e 0000 quer dizer sem data (R18). Convenção nossa; a fonte não diz o que fazer com esses valores. | getInfo | `dr-a14` seção A14, fórmula do fator (1000 a 9999) | convention | cited |
| `boleto.R21` | Campos da arrecadação (getInfo): segmento = posição 2; identificador = posição 3; empresa = posições 16 a 19 (4 caracteres) ou, no segmento 6 (CNPJ numérico), posições 16 a 23 (8 dígitos); campo livre = posições 20 a 44, ou 24 a 44 no segmento 6. Valor (identificador 6 e 8) ou referência (7 e 9) = posições 5 a 15. O campo livre é devolvido cru; a data de vencimento que ele pode trazer não é lida. | getInfo | `febraban-arrecadacao-v8` [pages 6 a 8], itens 05 (identificação do segmento, campos 16 a 44) e 08 | consensus | read |
| `boleto.R22` | Valor da arrecadação (identificador 6 e 8): 11 posições, dado como texto decimal com 2 casas ('143.59'). O layout diz "em reais" e 11 posições, mas não diz as casas decimais. Não confirmado (ponto 4). | getInfo | `febraban-arrecadacao-v8` [page 5], item E ("em reais"; 11 posições) | consensus | unconfirmed |
| `boleto.R23` | Opção `asOf` (data ISO `YYYY-MM-DD`). Data inexistente ou fora do formato: `invalid_argument` (C-OPT-2). Opção desconhecida: `invalid_argument` (C-OPT-1). As opções são checadas antes do valor. | getInfo | convenção (C-NORM, DEC-47) | convention | n/a |
| `boleto.R24` | `format` recebe o código de barras de 44 dígitos depois da R2. Uma LD de 47 ou 48 dígitos levanta `invalid_input` (R15). Confere só a forma, não os DVs (C-SIG-2). Código de barras bancário (primeiro dígito diferente de 8) dá a LD de 47 dígitos da R25; código de barras de arrecadação (primeiro dígito 8) dá a LD de 48 dígitos em quatro blocos, cada um com o DV da R10 e da R11 (módulo pelo identificador, R8) | format | `febraban-fb-0061-2021` anexo V item 2.3.4 (campos e DVs, lido); `febraban-arrecadacao-v8` páginas 5 e 14-16 (lido); C-SIG-2 | consensus | unconfirmed |
| `boleto.R25` | Máscara da LD bancária: `AAAAA.AAAAA BBBBB.BBBBBB CCCCC.CCCCCC D EEEEEEEEEEEEEE`. Os campos 1 a 3 são os campos bancários da R6 com seus DVs, e um ponto depois do 5º dígito; o campo 4 é a posição 5 do código de barras (o DAC); o campo 5 são as posições 6 a 19 (fator e valor). Máscara da LD de arrecadação: cada bloco de 11 dígitos, um hífen, o seu DV, e um espaço entre blocos (`84670000001-7 43590024020-9 02405000243-5 84221010811-9`) | format, generate | `dr-a14` seção A14 (LDs impressas, secundária); R6; R10 | consensus | cited |
| `boleto.R26` | `generate` devolve um código de barras bancário aleatório de 44 dígitos: código do banco (3 dígitos), moeda 9, fator (4 dígitos) e valor (10 dígitos) aleatórios, campo livre (25 dígitos) aleatório. O primeiro dígito não é 8. O DAC (R4) é calculado. Com `formatted: true` devolve a LD da R25. Só dado de teste (C-SIG-5). Opção `formatted` (padrão `false`) | generate | R4 (DAC); C-SIG-5; C-SIG-8 (generate é a única aleatoriedade) | convention | - |

## Algoritmos e mapas

Os algoritmos usam as posições do código de barras de 44 dígitos (d1 a d44). "Da direita para a esquerda" começa em d44.

**A1. DAC bancário (posição 5), R4.**

1. Pegue as 43 posições d1 a d4 e d6 a d44. Deixe de fora d5 (o DAC).
2. Da direita para a esquerda, multiplique por 2, 3, 4, 5, 6, 7, 8, 9 e recomece em 2 (pesos cíclicos 2 a 9).
3. s = soma dos produtos. r = s mod 11.
4. DAC = 11 - r. Se o resultado for 10 ou 11 (r = 1 ou r = 0), DAC = 1. Resto 10 dá DAC 1 pela mesma conta. (A Carta-Circular: "restos 0, 10 ou 1" dão DV 1, página 4.)
5. Válido se d5 = DAC.

Mapa M11-B (bancário): linha de restos, linha de DAC.

| r = s mod 11 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| DAC | 1 | 1 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 |

**A2. DV de campo bancário (campos 1, 2 e 3 da LD), R5.**

1. Use só os dígitos de dados do campo, sem o DV. Campo 1 tem 9 dígitos; campos 2 e 3 têm 10.
2. Da direita para a esquerda, multiplique alternando 2 e 1 (o dígito mais à direita leva 2).
3. Cada produto p > 9 entra com a soma dos seus dígitos (para p de 10 a 18, é p - 9).
4. s = soma. r = s mod 10. DV = (10 - r) mod 10.
5. Válido se o DV é o último dígito do campo.

Mapa M10 (usado em A2 e A3): linha de restos, linha de DV.

| r = s mod 10 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|---|
| DV | 0 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 |

**A3. DV geral de arrecadação, módulo 10 (identificador 6 e 7), R9.**

1. Pegue as 43 posições que não são a 4 (posições 1 a 3 e 5 a 44).
2. Da direita para a esquerda, multiplique alternando 2 e 1. Produto > 9 entra com a soma dos dígitos.
3. s = soma. r = s mod 10. DV = (10 - r) mod 10.
4. Válido se o DV é igual à posição 4. Confere com o texto lido (página 15): soma 139, resto 9, DV 1.

Usa o mapa M10.

**A4. DV geral de arrecadação, módulo 11 (identificador 8 e 9), R9.**

1. Pegue as 43 posições que não são a 4.
2. Da direita para a esquerda, multiplique por 2, 3, ..., 9 e recomece em 2 (pesos cíclicos 2 a 9).
3. s = soma. r = s mod 11.
4. DV = 0 se r = 0 ou r = 1; se r = 10, DV = 1; senão DV = 11 - r. (Texto lido, página 17: "resto 0 ou 1 ... 0"; "quando for 10 ... 1".)
5. Válido se o DV é igual à posição 4. Confere com o texto lido (página 17): soma 705, resto 1, DV 0.

Mapa M11-A (arrecadação): linha de restos, linha de DV.

| r = s mod 11 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| DV | 0 | 0 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 |

Os dois mapas mod 11 (M11-B e M11-A) diferem em r = 0 e r = 1: o bancário dá 1 e o de arrecadação dá 0. Não reutilize uma rotina para os dois.

**A5. Fator de vencimento e data (getInfo), R13, R18, R19 e R20.**

1. Fator 0000: sem data (R18). Fator fora de 1000 a 9999 (e diferente de 0000): `invalid_input` (R20).
2. Fator f entre 1000 e 9999 repete a cada 9000 dias. Dias contados de 07/10/1997 até o vencimento: fator = ((dias - 1000) mod 9000) + 1000 (R13, fonte `dr-a14`).
3. Com `asOf`: a data é a única com fator f no intervalo (asOf - 4500 dias, asOf + 4500 dias].
4. Sem `asOf`: a data é a única com fator f no intervalo [22/02/2025, 22/02/2025 + 9000 dias). É o ciclo que começa no último reinício citado.
5. Exemplos: 21/02/2025 dá 9999; 22/02/2025 dá 1000; 20/12/2026 dá 1666; 20/01/2027 dá 1697 (`dr-a14`, conferido por script).

**A6. LD bancária para código de barras, R6.**

Entrada: 47 dígitos L1 a L47, sem separadores.

1. Campo 1 = L1 a L10 (L10 é DV1). Campo 2 = L11 a L21 (L21 é DV2). Campo 3 = L22 a L32 (L32 é DV3). Campo 4 = L33 (DAC). Campo 5 = L34 a L47.
2. Código de barras = L1 a L4, L33, L34 a L47, L5 a L9, L11 a L20, L22 a L31. Ordem: posições 1-4, 5 (DAC), 6-19, 20-24, 25-34, 35-44.
3. Confira DV1, DV2 e DV3 (A2) e o DAC (A1) no código de barras montado.

**A7. LD de arrecadação para código de barras, R10.**

1. Entrada: 48 dígitos. Bloco k = 12 dígitos: 11 de dados e 1 de DV. Blocos 1 a 4.
2. Código de barras = os 11 dígitos de dados de cada bloco, em ordem (44 dígitos).
3. Confira o DV de cada bloco com o módulo do identificador (posição 3, R8; mesmos pesos e mapa do DV geral, R11) e confira R9 no código de barras montado.

### Casos de borda

- `""` e `"   "`: `false` (R1). `parse` dá `invalid_input`.
- `"00196.100000000123450000001234567890123456789"`: ponto dentro do código de barras. Aceito como se não houvesse ponto (R2). Convenção.
- LD bancária com `-` no lugar de `.`: aceita (R2). Convenção.
- Letras, maiúsculas ou minúsculas: `false` (R2).
- Dígitos de largura total (ex.: `０`): `false` (C-NORM-4).
- 43, 46, 49 ou 50 dígitos: `false` (R1).
- 44 zeros: `false`. r = 0, DAC esperado 1, posição 5 é 0 (R4).
- 44 oitos: `false`. Primeiro dígito 8, identificador 8 (mod 11). DV geral esperado 5, posição 4 é 8 (R9).
- Código de barras que começa com 8 com identificador de 0 a 5: `false` (R8; convenção, ponto 3).
- LD de 48 dígitos que não começa com 8: `false` (R3).
- LD de 47 dígitos que começa com 8: `false` (R3, correção desta revisão: não existe código de barras bancário com 8).
- LD bancária com um DV de campo errado: `false` (R5). Ponto 1 trata o caso de `parse`.
- Situação 2 (código 988, moeda 0): `isValid` aceita se os DVs conferem (R12); `getInfo` dá `unsupported` (R17).
- Fator 0000: `isValid` aceita se os DVs conferem; `getInfo` dá `dueDate` `null` (R18).
- Fator entre 0001 e 0999: `isValid` aceita (R12); `getInfo` dá `invalid_input` (R20).
- Valor zero: `getInfo` dá `"0.00"` (R16).
- `asOf` com data inexistente ou formato errado: `invalid_argument` (R23).
- `asOf` perto do ano 1 ou do ano 9999 que leva a data para fora dos anos 0001 a 9999: `invalid_argument` (R19).
- Opção desconhecida: `invalid_argument` (C-OPT-1).
- Mais de 256 caracteres: `false` (C-NORM-8).

## Exemplos

Todos os exemplos foram conferidos por script independente do texto (vetores em `contract.json`, campo `cases`). Cada linha "derivado" é conta nossa sobre as regras acima; não é fonte. Os exemplos de `dr-a14` vêm impressos nela. A tabela abaixo é a mesma de `contract.json`.

| Entrada | Função | Resultado | Regras | Tipo de caso | Fonte |
|---|---|---|---|---|---|
| `00196100000000123450000001234567890123456789` | isValid | `true` | R3, R4 | secondary | `dr-a14` (seção A14, código de barras bancário impresso (DAC 6)) |
| `00190.00009 01234.567897 01234.567897 6 10000000012345` | isValid | `true` | R5, R6 | secondary, masked | `dr-a14` (seção A14, linha digitável impressa do mesmo exemplo) |
| `00190000090123456789701234567897610000000012345` | isValid | `true` | R6 | derived | derivado de `boleto.R6` |
| `34191999900000000001091234567851234567890000` | isValid | `true` | R4 | secondary | `dr-a14` (seção A14, "caso r=0 → DAC=1") |
| `00191100000000123450000001234567890123456787` | isValid | `true` | R4 | derived | derivado de `boleto.R4` |
| `00191100000000123450123456789012345678901204` | isValid | `true` | R4 | derived | derivado de `boleto.R4` |
| `00197100000000123450000001234567890123456789` | isValid | `false` | R4 | derived | derivado de `boleto.R4` |
| `00000000000000000000000000000000000000000000` | isValid | `false` | R4 | derived | derivado de `boleto.R4` |
| `00190000080123456789701234567897610000000012345` | isValid | `false` | R5 | derived | derivado de `boleto.R5` |
| `00190000090123456789801234567897610000000012345` | isValid | `false` | R5 | derived | derivado de `boleto.R5` |
| `00190000090123456789701234567898610000000012345` | isValid | `false` | R5 | derived | derivado de `boleto.R5` |
| `00190000090123456789701234567897510000000012345` | isValid | `false` | R6 | derived | derivado de `boleto.R6` |
| `0019000009012345678970123456789761000000001234` | isValid | `false` | R1 | derived | derivado de `boleto.R1` |
| `001900000901234567897012345678976100000000123450` | isValid | `false` | R1 | derived | derivado de `boleto.R1` |
| `0019610000000012345000000123456789012345678` | isValid | `false` | R1 | derived | derivado de `boleto.R1` |
| `001961000000001234500000012345678901234567890` | isValid | `false` | R1 | derived | derivado de `boleto.R1` |
| `00196100000000123450A00001234567890123456789` | isValid | `false` | R2 | convention | `C-NORM-4` |
| `００１９６100000000123450000001234567890123456789` | isValid | `false` | R2 | convention | `C-NORM-4` |
| `   ` | isValid | `false` | R1 | convention | `C-NORM-2` |
| `  00196100000000123450000001234567890123456789	` | isValid | `true` | R2 | convention | `C-NORM-2` |
| `0019 6100 0000 0012 3450 0000 0123 4567 8901 2345 6789` | isValid | `true` | R2 | convention, masked | `C-NORM-3` |
| `90495166600000001001234567890123456789012345` | isValid | `true` | R3, R4 | derived | derivado de `boleto.R3` |
| `98802000000123456781234567890123456789012345` | isValid | `true` | R4, R12 | derived | derivado de `boleto.R12` |
| `23797000000000010009999999999999999999999999` | isValid | `true` | R4, R12 | derived | derivado de `boleto.R12` |
| `80190123465678901234356789012343616660000012345` | isValid | `false` | R3 | derived | derivado de `boleto.R3` |
| `84670000001435900240200240500024384221010811` | isValid | `true` | R3, R7, R8, R9 | secondary | `dr-a14` (seção A14, código de barras de arrecadação impresso (id 6)) |
| `84670000001-7 43590024020-9 02405000243-5 84221010811-9` | isValid | `true` | R10, R11 | secondary, masked | `dr-a14` (seção A14, linha digitável impressa (id 6)) |
| `85880000002500000642026122000000000000123456` | isValid | `true` | R8, R9 | secondary | `dr-a14` (seção A14, código de barras de arrecadação impresso (id 8)) |
| `85880000002-4 50000064202-0 61220000000-6 00000123456-0` | isValid | `true` | R10, R11 | secondary, masked | `dr-a14` (seção A14, linha digitável impressa (id 8)) |
| `84750000001435900240200240500024384221010811` | isValid | `true` | R8, R9 | derived | derivado de `boleto.R9` |
| `85960000002500000642026122000000000000123456` | isValid | `true` | R8, R9 | derived | derivado de `boleto.R9` |
| `85800005002500000642026122000000000000123456` | isValid | `true` | R9 | derived | derivado de `boleto.R9` |
| `85800007002500000642026122000000000000123456` | isValid | `true` | R9 | derived | derivado de `boleto.R9` |
| `82810000001234501234567890123456789012345605` | isValid | `true` | R9 | derived | derivado de `boleto.R9` |
| `82910000001234501234567890123456789012345604` | isValid | `true` | R9 | derived | derivado de `boleto.R9` |
| `86610000001234512345678123456789012345678901` | isValid | `true` | R9 | derived | derivado de `boleto.R9` |
| `84680000001435900240200240500024384221010811` | isValid | `false` | R9 | derived | derivado de `boleto.R9` |
| `84370000001435900240200240500024384221010811` | isValid | `false` | R8 | derived | derivado de `boleto.R8` |
| `84070000001435900240200240500024384221010811` | isValid | `false` | R8 | derived | derivado de `boleto.R8` |
| `74670000001435900240200240500024384221010811` | isValid | `false` | R3 | derived | derivado de `boleto.R3` |
| `88888888888888888888888888888888888888888888` | isValid | `false` | R9 | derived | derivado de `boleto.R9` |
| `858800000025000006420261220000000000001234569` | isValid | `false` | R1 | derived | derivado de `boleto.R1` |
| `8588000000250000064202612200000000000012345` | isValid | `false` | R1 | derived | derivado de `boleto.R1` |
| `85880000002-4 50000064202-0 61220000000-5 00000123456-0` | isValid | `false` | R10 | derived | derivado de `boleto.R10` |
| `84670000001-7 43590024020-9 02405000243-6 84221010811-9` | isValid | `false` | R10 | derived | derivado de `boleto.R10` |
| `84670000001-8 43590024020-9 02405000243-5 84221010811-9` | isValid | `false` | R10 | derived | derivado de `boleto.R10` |
| `84670000001-7 43590024020-9 02405000243-5 84221010811-8` | isValid | `false` | R10 | derived | derivado de `boleto.R10` |
| `85880000002-4 50000064202-0 61220000000-6 00000123456-1` | isValid | `false` | R10 | derived | derivado de `boleto.R10` |
| `846700000017435900240209024050002435842210108119` | isValid | `true` | R10 | derived | derivado de `boleto.R10` |
| `828300000015234501234567789012345675890123456041` | isValid | `true` | R10, R11 | derived, unconfirmed | derivado de `boleto.R11` |
| `858800000024500000642020612200000006000001234560` | isValid | `true` | R10 | derived | derivado de `boleto.R10` |
| `746700000017435900240209024050002435842210108119` | isValid | `false` | R3 | derived | derivado de `boleto.R3` |
| `846700000017435900240209024050002435842210108118` | isValid | `false` | R10 | derived | derivado de `boleto.R10` |
| `00196100000000123450000001234567890123456789` | parse | `00196100000000123450000001234567890123456789` | R1, R2, R15 | secondary | `dr-a14` (seção A14, código de barras impresso) |
| `0019 6100 0000 0012 3450 0000 0123 4567 8901 2345 6789` | parse | `00196100000000123450000001234567890123456789` | R2, R15 | convention, masked | `C-NORM-3` |
| `00190.00009 01234.567897 01234.567897 6 10000000012345` | parse | `invalid_input` | R15 | convention, masked | `DEC-47` |
| `00190000090123456789701234567897610000000012345` | parse | `invalid_input` | R15 | convention | `DEC-47` |
| `84670000001-7 43590024020-9 02405000243-5 84221010811-9` | parse | `invalid_input` | R15 | convention, masked | `DEC-47` |
| `0019610000000012345000000123456789012345678` | parse | `invalid_input` | R15 | derived | derivado de `boleto.R1` |
| `00197100000000123450000001234567890123456789` | parse | `00197100000000123450000001234567890123456789` | R15 | convention | `C-SIG-2` |
| `85880000002500000642026122000000000000123456` | parse | `85880000002500000642026122000000000000123456` | R15 | convention | `C-SIG-2` |
| `0019A100000000012345000000123456789012345678` | parse | `invalid_input` | R2 | convention | `C-NORM-4` |
| `""` | parse | `invalid_input` | R1 | convention | `C-NORM-1` |
| `00196100000000123450000001234567890123456789` | getInfo | `type=bancario, bankCode=001, currency=9, dueDate=2025-02-22, amount=123.45, segment=null, valueType=null, reference=null, companyId=null, freeField=0000001234567890123456789` | R13, R16, R19 | secondary | `dr-a14` (seção A14 (fator 1000 em 22/02/2025); Carta-Circular 2.926 (campos)) |
| `00196100000000123450000001234567890123456789` | getInfo (asOf=2025-02-22) | `type=bancario, bankCode=001, currency=9, dueDate=2025-02-22, amount=123.45, segment=null, valueType=null, reference=null, companyId=null, freeField=0000001234567890123456789` | R19 | derived | derivado de `boleto.R19` |
| `00190.00009 01234.567897 01234.567897 6 10000000012345` | getInfo | `type=bancario, bankCode=001, currency=9, dueDate=2025-02-22, amount=123.45, segment=null, valueType=null, reference=null, companyId=null, freeField=0000001234567890123456789` | R6, R16 | secondary, masked | `dr-a14` (seção A14, linha digitável impressa) |
| `00190000090123456789701234567897610000000012345` | getInfo (asOf=2025-02-22) | `type=bancario, bankCode=001, currency=9, dueDate=2025-02-22, amount=123.45, segment=null, valueType=null, reference=null, companyId=null, freeField=0000001234567890123456789` | R6, R19 | derived | derivado de `boleto.R6` |
| `00198999900000123450123456789012345678901234` | getInfo (asOf=2025-02-21) | `type=bancario, bankCode=001, currency=9, dueDate=2025-02-21, amount=123.45, segment=null, valueType=null, reference=null, companyId=null, freeField=0123456789012345678901234` | R13, R19 | secondary | `dr-a14` (seção A14 e kmee-fator-2025: fator 9999 em 21/02/2025) |
| `00198999900000123450123456789012345678901234` | getInfo (asOf=2025-02-22) | `type=bancario, bankCode=001, currency=9, dueDate=2025-02-21, amount=123.45, segment=null, valueType=null, reference=null, companyId=null, freeField=0123456789012345678901234` | R19 | derived | derivado de `boleto.R19` |
| `00193100000000123450123456789012345678901234` | getInfo (asOf=2025-02-21) | `type=bancario, bankCode=001, currency=9, dueDate=2025-02-22, amount=123.45, segment=null, valueType=null, reference=null, companyId=null, freeField=0123456789012345678901234` | R13, R19 | secondary | `dr-a14` (seção A14 e kmee-fator-2025: fator 1000 em 22/02/2025) |
| `00193100000000123450123456789012345678901234` | getInfo (asOf=2000-07-03) | `type=bancario, bankCode=001, currency=9, dueDate=2000-07-03, amount=123.45, segment=null, valueType=null, reference=null, companyId=null, freeField=0123456789012345678901234` | R19 | derived | derivado de `boleto.R19` |
| `00195166600000123450123456789012345678901234` | getInfo (asOf=2026-12-20) | `type=bancario, bankCode=001, currency=9, dueDate=2026-12-20, amount=123.45, segment=null, valueType=null, reference=null, companyId=null, freeField=0123456789012345678901234` | R13, R19 | secondary | `dr-a14` (seção A14: 20/12/2026 dá o fator 1666) |
| `00195166600000123450123456789012345678901234` | getInfo | `type=bancario, bankCode=001, currency=9, dueDate=2026-12-20, amount=123.45, segment=null, valueType=null, reference=null, companyId=null, freeField=0123456789012345678901234` | R19 | derived | derivado de `boleto.R19` |
| `00194169700000123450123456789012345678901234` | getInfo (asOf=2027-01-20) | `type=bancario, bankCode=001, currency=9, dueDate=2027-01-20, amount=123.45, segment=null, valueType=null, reference=null, companyId=null, freeField=0123456789012345678901234` | R13, R19 | secondary | `dr-a14` (seção A14: 20/01/2027 dá o fator 1697) |
| `23797000000000010009999999999999999999999999` | getInfo (asOf=2026-12-20) | `type=bancario, bankCode=237, currency=9, dueDate=null, amount=10.00, segment=null, valueType=null, reference=null, companyId=null, freeField=9999999999999999999999999` | R18 | derived | derivado de `boleto.R18` |
| `00194166600000000000123456789012345678901234` | getInfo (asOf=2026-12-20) | `type=bancario, bankCode=001, currency=9, dueDate=2026-12-20, amount=0.00, segment=null, valueType=null, reference=null, companyId=null, freeField=0123456789012345678901234` | R16 | derived | derivado de `boleto.R16` |
| `00199050000000123450123456789012345678901234` | getInfo | `invalid_input` | R20 | derived | derivado de `boleto.R20` |
| `00197100000000123450000001234567890123456789` | getInfo | `invalid_check_digit` | R14 | derived | derivado de `boleto.R14` |
| `0019610000000012345000000123456789012345678` | getInfo | `invalid_input` | R14 | derived | derivado de `boleto.R14` |
| `00196100000000123450000001234567890123456789` | getInfo (asOf=2026-02-30) | `invalid_argument` | R23 | convention | `C-OPT-2` |
| `00195166600000123450123456789012345678901234` | getInfo (asOf=9999-12-31) | `invalid_argument` | R19, R23 | convention | `boleto.R19` |
| `00197600000000123450123456789012345678901234` | getInfo (asOf=0001-01-01) | `invalid_argument` | R19, R23 | convention | `boleto.R19` |
| `""` | getInfo (asOf=2026-02-30) | `invalid_argument` | R23 | convention | `C-SIG-12` |
| `00196100000000123450000001234567890123456789` | getInfo (foo=True) | `invalid_argument` | R23 | convention, unknown-option | `C-OPT-1` |
| `98802000000123456781234567890123456789012345` | getInfo | `unsupported` | R17 | derived | derivado de `boleto.R17` |
| `98803000000123456781234567890123456789012345` | getInfo | `invalid_check_digit` | R14 | derived | derivado de `boleto.R14` |
| `84670000001435900240200240500024384221010811` | getInfo | `type=arrecadacao, bankCode=null, currency=null, dueDate=null, amount=143.59, segment=4, valueType=6, reference=null, companyId=0024, freeField=0200240500024384221010811` | R21, R22 | secondary, unconfirmed | `dr-a14` (seção A14, código de barras impresso (id 6, segmento 4)) |
| `84670000001-7 43590024020-9 02405000243-5 84221010811-9` | getInfo | `type=arrecadacao, bankCode=null, currency=null, dueDate=null, amount=143.59, segment=4, valueType=6, reference=null, companyId=0024, freeField=0200240500024384221010811` | R10, R21, R22 | secondary, unconfirmed, masked | `dr-a14` (seção A14, linha digitável impressa (id 6)) |
| `85880000002500000642026122000000000000123456` | getInfo | `type=arrecadacao, bankCode=null, currency=null, dueDate=null, amount=250.00, segment=5, valueType=8, reference=null, companyId=0064, freeField=2026122000000000000123456` | R21, R22 | secondary, unconfirmed | `dr-a14` (seção A14, código de barras impresso (id 8, segmento 5)) |
| `85880000002-4 50000064202-0 61220000000-6 00000123456-0` | getInfo | `type=arrecadacao, bankCode=null, currency=null, dueDate=null, amount=250.00, segment=5, valueType=8, reference=null, companyId=0064, freeField=2026122000000000000123456` | R10, R21, R22 | secondary, unconfirmed, masked | `dr-a14` (seção A14, linha digitável impressa (id 8)) |
| `84750000001435900240200240500024384221010811` | getInfo | `type=arrecadacao, bankCode=null, currency=null, dueDate=null, amount=null, segment=4, valueType=7, reference=00000014359, companyId=0024, freeField=0200240500024384221010811` | R21 | derived | derivado de `boleto.R21` |
| `85960000002500000642026122000000000000123456` | getInfo | `type=arrecadacao, bankCode=null, currency=null, dueDate=null, amount=null, segment=5, valueType=9, reference=00000025000, companyId=0064, freeField=2026122000000000000123456` | R21 | derived | derivado de `boleto.R21` |
| `86610000001234512345678123456789012345678901` | getInfo | `type=arrecadacao, bankCode=null, currency=null, dueDate=null, amount=123.45, segment=6, valueType=6, reference=null, companyId=12345678, freeField=123456789012345678901` | R21, R22 | derived, unconfirmed | derivado de `boleto.R21` |
| `86620000000000012345678123456789012345678901` | getInfo | `type=arrecadacao, bankCode=null, currency=null, dueDate=null, amount=0.00, segment=6, valueType=6, reference=null, companyId=12345678, freeField=123456789012345678901` | R22 | derived, unconfirmed | derivado de `boleto.R22` |
| `84680000001435900240200240500024384221010811` | getInfo | `invalid_check_digit` | R14 | derived | derivado de `boleto.R9` |
| `85880000002-4 50000064202-0 61220000000-5 00000123456-0` | getInfo | `invalid_check_digit` | R14 | derived | derivado de `boleto.R10` |
| `858800000025000006420261220000000000001234569` | getInfo | `invalid_input` | R14 | derived | derivado de `boleto.R1` |
| `00196100000000123450000001234567890123456789` | format | `00190.00009 01234.567897 01234.567897 6 10000000012345` | R24, R25 | secondary | `dr-a14` (LD impressa do mesmo exemplo); campos recalculados e conferidos |
| `84670000001435900240200240500024384221010811` | format | `84670000001-7 43590024020-9 02405000243-5 84221010811-9` | R24, R25 | secondary | `dr-a14` (LD de arrecadação impressa); DVs recalculados e conferidos (R10, R11) |
| `00190000090123456789701234567897610000000012345` (LD de 47 dígitos) | format | erro `invalid_input` | R24 | derived | é preciso um código de barras de 44 dígitos. LD é recusada, como na R15 |

Ida e volta (C-SIG-3): vale para as formas em que `parse` tem sucesso (código de barras de 44 dígitos). Para LD, ver ponto 1.

## Pontos em aberto

1. **LD em `parse` e `getInfo` (DEC-47).** `parse` aceita só o código de barras; LD dá `invalid_input`. `getInfo` aceita LD, como `isValid` (C-SIG-6). Recomendação: manter DEC-47 agora, com `parse` só para código de barras. Se a LD também tiver de entrar em `parse`, a regra é simples: `parse` confere os DVs da LD (como `isValid`) antes de montar o código de barras. Assim um DV errado não vira código válido, e o motivo de DEC-47 deixa de valer. Decisão pendente DEC-85.
2. **Forma canônica.** Código de barras de 44 dígitos (DEC-47). Sem mudança.
3. **Identificadores 0 a 5 e primeiro dígito 8.** O layout de arrecadação (lido) define só 6 a 9 para o identificador; 0 a 5 ficam como convenção (`false`). O primeiro dígito 8 é "constante 8 para identificar arrecadação" (página 6). Seis códigos do STR começam com 8 (803, 804, 805, 807, 808 e 810, em `bcb-participantes-str`), mas nenhum participa da compensação (coluna "Participa_da_Compe" = Não). Recomendação: manter R3. O STR não diz se algum deles emite boleto.
4. **Casas decimais e blocos (R11, R22).** O layout de arrecadação diz "em reais" e 11 posições, mas não diz as casas decimais do valor. Usamos 2 casas (não confirmado). Os blocos da LD usam os pesos e o mapa do DV geral: o layout não diz isso, mas as oito LDs impressas (`dr-a14`) batem, e não há exemplo impresso de resto 10 nos blocos (não confirmado).
5. **Layout de arrecadação.** Resolvido: o texto lido é o layout versão 08 (vigência 01/06/2026), o mesmo arquivo de `sources.json`.
6. **Texto bancário.** Resolvido para os campos e os DVs (FB-0061, anexo V). Continua em aberto a fórmula do fator: o campo 5 manda para o "anexo VI", que no texto lido trata de devoluções. Ver ponto 9.
7. **Data da Carta-Circular 2.926/2000.** O texto lido diz 24/07/2000, e o corpo do PDF também: o `pdftotext` em `spec/evidence/bcb-cc-2926-2000.pdf` lê "Brasília, 24 de julho de 2000" (conferido em 2026-12-24). A nota 90 da compilação e o título nos metadados do PDF dizem 25/07/2000. Resolvido pela data da própria carta, não pelos metadados.
8. **Exemplos impressos do layout.** Os exemplos de cálculo do layout (itens 08 e 10, páginas 14 a 17) usam identificador 2, que o próprio layout não define (6 a 9). Eles provam a conta (somas 139 e 705), mas não entram como vetores de `isValid`. Os vetores de LD e de código de barras impressos vêm de `dr-a14` (nota 17 é `unknown_url`).
9. **Fator e data (R19, R23).** Decisão pendente DEC-85. Recomendação: (a) com `asOf`, a data com esse fator mais perto de `asOf`, na janela de 4500 dias para cada lado; isso cobre qualquer par emissão e vencimento a menos de 12 anos. (b) Sem `asOf`, o ciclo que começa em 22/02/2025 (último reinício citado), até 22/02/2025 + 9000 dias. Alternativas: exigir `asOf` (sem ele, `invalid_argument`). C-SIG-11 não serve de regra: o fator não é linha de tabela, e "contar todas as datas" não dá uma data. O padrão em 22/02/2025 perde validade quando esse ciclo acabar (por volta de 2049).
10. **Fonte do reinício (22/02/2025).** Só `dr-a14` e o blog Kmee (ambos Tier 2) dão a data. Precisamos de uma segunda fonte (Carta, Circular ou FEBRABAN) para o reinício.
11. **Situação 2 (R17).** Em `isValid`, fechado: os DVs da Situação 2 são os mesmos (FB-0061, campos 1 a 4). Em `getInfo`, decisão pendente DEC-85. Recomendação: `unsupported` até decidir a saída do ISPB. Alternativa: devolver o ISPB em campo próprio.
12. **Segmentos 0 e 8 (R12).** O layout define os segmentos 1 a 7 e 9. `isValid` hoje aceita 0 e 8, porque R12 não confere o segmento. Decisão pendente DEC-85. Opções: (a) manter R12; (b) recusar 0 e 8. Recomendação: (b), porque o layout lido não define esses segmentos.
13. **A Carta-Circular ainda vale?** A Res. 443 revoga a Circular 3.598 (e a 3.656 e a 3.956) e não cita a Carta 2.926. Não conferimos se a Carta segue em vigor. R4, R6, R16 e R18 se apoiam nela.
14. **Fator entre 0001 e 0999 (R20).** Convenção: `getInfo` dá `invalid_input`; `isValid` aceita (R12). Recomendação: manter.
15. **Valor zero.** Valor zero vira `"0.00"`, não `null`. A Carta-Circular (página 3) diz que sem valor no código de barras vai zero. Recomendação: manter.
