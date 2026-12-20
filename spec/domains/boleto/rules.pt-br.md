# Boleto (`boleto`)

> Proveniência: **consensus** · Status da fonte: **report** · Família: `payments` · Catálogo: `boleto.isValid`, `boleto.format`, `boleto.parse`, `boleto.generate`, `boleto.getInfo` · Status: ship (D9)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

Boleto é a cobrança impressa com código de barras. Há dois layouts com regras de dígito verificador (DV) diferentes:

- **Boleto bancário**: código de barras de 44 dígitos e linha digitável (LD) de 47 dígitos. Cobrança de banco.
- **Boleto de arrecadação**: código de barras de 44 dígitos que começa com 8, e LD de 48 dígitos. Pagamento de tributos e concessionárias.

O `isValid` confere a forma e os DVs. Não confere se o banco existe, o valor, a data de vencimento nem a moeda.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `dr-a14` | Deep research, seção A14 | 2 | `reports/phase1/deep-research.txt` linhas 424-453 | read | Única fonte das regras de DV, do fator e do layout. Os exemplos bancários estão nas linhas 440-443 e os de arrecadação nas linhas 449-453. Notas citadas no texto: 5, 6, 17, 24 e 90. Lista de referências: as notas 92 e 93 são os PDFs da FEBRABAN. A nota 17 é `unknown_url`. A nota 24 é uma lista de fontes do br-validators, não o layout. Conferimos a aritmética, não a proveniência |
| `res-bcb-443-2024` | Resolução BCB 443/2024 (de 12/12/2024) | 1 | `dr-a14` linhas 424-427 (nota 6 é a página da Circular 3.598, não da Res. 443) | report | Revoga a Circular BCB 3.598/2012 a partir de 03/02/2025, segundo o relatório. Não lida. Não sabemos se traz o algoritmo |
| `bcb-cc-2926-2000` (proposta) | Carta-Circular BCB 2.926/2000 | 1 | `dr-a14` linha 428 (nota 90) e `sources-5` linha 055 | report | Origem do fator de vencimento. Só a ferramenta de busca foi lida; o PDF foi hasheado, não lido. Data em conflito: 24/07/2000 no texto do relatório, 25/07/2000 na nota 90 e no metadado do PDF |
| `febraban-fb-0061-2021` | Convenção da Cobrança FEBRABAN FB-0061/2021 | 2 | `dr-a14` linha 428 (o texto cita a nota 24; a lista de referências dá o arquivo FEBRABAN na nota 92); `sources-5` linha 052 | report | Entidade do setor, não governo. Texto não lido ("Body not parsed"). Não confirma a regra de DAC |
| `febraban-arrecadacao-v8` | Layout Padrão de Arrecadação/Recebimento FEBRABAN v8 (11/05/2026) | 2 | `dr-a14` linhas 429-430 (o texto cita a nota 24; a lista de referências dá o arquivo FEBRABAN na nota 93) | report | Entidade do setor. Texto não lido. A URL do relatório tem o nome "Layout - Código de Barras - Versão 8" (mesmo arquivo de `sources-5` linha 053). Ver ponto em aberto 5 |
| `kmee-fator-2025` (proposta) | Blog Kmee, "Mudança no fator de vencimento dos boletos a partir de 22/02/2025" | 2 | `dr-a14` (nota 5) | report | Só para a data do reinício do fator. Lido pelo relatório, não por nós |

O que as fontes **não** resolvem: nenhum texto de layout FEBRABAN foi lido. As regras de DV e de fator vêm do relatório de pesquisa. A FEBRABAN é entidade do setor, não governo: `sources-5` dá o veredito "No" para boleto em fonte oficial. Por isso a proveniência é `consensus`, não `official`.

Citações erradas, não readicionar:
- Nota 24 do relatório (br-validators) como fonte do layout de arrecadação ou da Situação 2.
- Nota 17 do relatório (`unknown_url`) como fonte dos exemplos de arrecadação e da regra de DAC.

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros | Doc |
|---|---|---|---|---|---|
| `boleto.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) | este documento |
| `boleto.format` | format | `(value: string) -> string` (código de barras de 44 dígitos para LD com máscara; proposta) | nenhuma | `invalid_input` | behaviour doc: later phase |
| `boleto.parse` | parse | `(value: string) -> string` (código de barras canônico de 44 dígitos; proposta, ver ponto em aberto 1 e 2) | nenhuma | `invalid_input` | behaviour doc: later phase |
| `boleto.generate` | generate | `(options?) -> string` | a definir (ponto em aberto 9) | `invalid_argument` | behaviour doc: later phase (usa R13) |
| `boleto.getInfo` | inspect | `(value: string) -> Record` (tipo, fator, valor; a definir) | nenhuma | `invalid_input`, `invalid_check_digit` | behaviour doc: later phase (usa R13) |

`isValid` é da `core` 40 (catálogo). As demais funções não são deste documento; as assinaturas são propostas e não estão aprovadas.

## Normalização

- Valem C-NORM-1, C-NORM-2, C-NORM-4, C-NORM-7 e C-NORM-8. C-NORM-5 não se aplica: não há letras.
- Separadores (C-NORM-3): `.`, `-` e espaço ASCII, em qualquer posição e quantidade. O `-` só aparece na LD de arrecadação, mas aceitamos em todas as formas (convenção, R2).
- Alfabeto: dígitos ASCII `0`-`9`.
- Tamanhos exatos depois da normalização: 44 (código de barras), 47 (LD bancário), 48 (LD de arrecadação). Sem preenchimento.
- Forma canônica: proposta como código de barras de 44 dígitos (ponto em aberto 2).
- Máscaras de exibição, como o relatório imprime (secundário):
  - LD bancário: `00190.00009 01234.567897 01234.567897 6 10000000012345`. Ponto depois do 5º dígito dos campos 1 a 3; espaço entre campos.
  - LD de arrecadação: `84670000001-7 43590024020-9 02405000243-5 84221010811-9`. Traço antes do DV de cada bloco; espaço entre blocos.

## Regras

| Id da regra | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `boleto.R1` | Formas aceitas por `isValid`, depois da normalização: 44 dígitos (código de barras), 47 dígitos (LD bancário) ou 48 dígitos (LD de arrecadação). Qualquer outro tamanho: `false` | isValid | `dr-a14` linhas 431-453 ("44 dígitos ... 47 dígitos", "48 dígitos") | consensus | report |
| `boleto.R2` | Os separadores `.`, `-` e espaço saem antes da validação, em qualquer posição. Qualquer outro caractere, inclusive letra ou dígito não ASCII, torna o valor inválido | todas | C-NORM-3, C-NORM-4 | convention | n/a |
| `boleto.R3` | Código de barras de 44 dígitos com primeiro dígito 8 é de arrecadação (R7 a R11). Qualquer outro é bancário (R4 a R6). LD de 48 dígitos tem de começar com 8. LD de 47 dígitos é bancário | isValid | `dr-a14` linha 444 ("44 dígitos iniciados em 8") | consensus | report |
| `boleto.R4` | DAC bancário (posição 5 do código de barras). Ver algoritmo A1 e mapa A1 | isValid, getInfo, generate | `dr-a14` linhas 436-438 ("Módulo 11 sobre as 43 posições restantes ... dv ∈ {0, 10, 11} → 1") | consensus | report |
| `boleto.R5` | DV de cada um dos campos 1, 2 e 3 da LD bancária: mod 10. Ver algoritmo A2 e mapa M10 | isValid | `dr-a14` linhas 434-436 ("Módulo 10 ... dv = (10 - (s % 10)) % 10") | consensus | report |
| `boleto.R6` | LD bancária (47 dígitos). Campo 1 = posições 1-4 e 20-24 do código de barras, mais DV1. Campo 2 = posições 25-34, mais DV2. Campo 3 = posições 35-44, mais DV3. Campo 4 = posição 5 (DAC). Campo 5 = posições 6-19 (fator e valor; não conferido). Para validar, monte o código de barras e aplique R4 e R5 e confira o campo 4 com o DAC | isValid | `dr-a14` linhas 436-438 (campo 4 = posição 5; 47 dígitos). Divisão dos campos só pelo exemplo impresso (linhas 440-442), que este mapa reproduz | consensus | unconfirmed |
| `boleto.R7` | Código de barras de arrecadação: 44 dígitos. Posição 1 = 8. Posição 3 = identificador. Posição 4 = DV geral | isValid | `dr-a14` linhas 444-446 | consensus | report |
| `boleto.R8` | Identificador (posição 3): 6 e 7 usam mod 10 (R9 e R10); 8 e 9 usam mod 11. Outro valor: `false` | isValid, getInfo | `dr-a14` linhas 446-448 (valores 6, 7, 8, 9). Valores 0 a 5: convenção (ponto em aberto 3) | consensus | report |
| `boleto.R9` | DV geral (posição 4), calculado sobre as 43 posições que não são a 4. Mod 10 (identificador 6 e 7): algoritmo A3, mapa M10. Mod 11 (identificador 8 e 9): algoritmo A4, mapa M11 de arrecadação | isValid, getInfo, generate | `dr-a14` linhas 446-448 ("DV Geral ocupa a posição 4"; "r ∈ {0, 1} → dv = 0"). Escopo de 43 posições: reproduzido pelos dois exemplos impressos | consensus | report |
| `boleto.R10` | LD de arrecadação: 48 dígitos em 4 blocos de 11 dígitos mais DV. Bloco 1 = posições 1-11, bloco 2 = 12-22, bloco 3 = 23-33, bloco 4 = 34-44. O DV de cada bloco usa o módulo do identificador (R8) sobre os 11 dígitos do bloco. O bloco 1 inclui a posição 4 | isValid | `dr-a14` linhas 444-446 ("4 blocos de 11 + DV"). Módulo por bloco: reproduzido pelos dois exemplos impressos | consensus | report |
| `boleto.R11` | Pesos dos DVs de arrecadação: mod 10 com pesos 2 e 1; mod 11 com pesos 2 a 9 cíclicos da direita. São os mesmos pesos do bancário. O relatório não diz os pesos de arrecadação; os exemplos impressos batem | isValid (R9, R10) | `dr-a14` linhas 449-453 (exemplos). Sem texto de layout lido | consensus | unconfirmed |
| `boleto.R12` | `isValid` não confere: fator de vencimento, dígito da moeda (posição 4 do código de barras bancário), código do banco, segmento, identificação da empresa e Situação (1 ou 2). Os DVs valem do mesmo jeito | isValid | Convenção: as fontes não dão regra comum para estes campos. Situação 2: `dr-a14` linhas 439-440 (Tier 2, não lido) | convention | n/a |
| `boleto.R13` | Fator de vencimento (só `getInfo` e `generate`): dias contados desde 07/10/1997 até o vencimento; fator = ((dias - 1000) mod 9000) + 1000. Fator 9999 em 21/02/2025; volta a 1000 em 22/02/2025. Origem: Carta-Circular BCB 2.926/2000. Circular BCB 3.598/2012 revogada a partir de 03/02/2025 pela Resolução BCB 443/2024. Ver algoritmo A5 | getInfo, generate | `dr-a14` linhas 431-433 e 424-427; `bcb-cc-2926-2000` (proposta); `res-bcb-443-2024`; `kmee-fator-2025` (proposta, nota 5) | consensus | report |

### Algoritmos e mapas: boleto bancário (grupo A)

**A1. DAC bancário (posição 5), R4.**

1. Pegue os 44 dígitos d1 a d44 do código de barras.
2. Deixe de fora d5 (o DAC). Sobram 43 dígitos, na ordem d1 a d4 e d6 a d44.
3. Da direita para a esquerda, multiplique por 2, 3, 4, 5, 6, 7, 8, 9 e de novo 2, 3 ... (pesos cíclicos 2 a 9).
4. s = soma dos produtos. r = s mod 11.
5. DAC = 11 - r. Se DAC for 10 ou 11 (isto é, r = 1 ou r = 0), DAC = 1.
6. Válido se d5 = DAC.

Mapa M11-B (boleto bancário): linha de restos, linha de DAC.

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

### Algoritmos e mapas: boleto de arrecadação (grupo B)

**A3. DV geral de arrecadação (posição 4), mod 10 (identificador 6 e 7), R9.**

1. Pegue as 43 posições do código de barras que não são a 4 (posições 1-3 e 5-44).
2. Da direita para a esquerda, multiplique alternando 2 e 1. Produto > 9 entra com a soma dos dígitos.
3. s = soma. r = s mod 10. DV = (10 - r) mod 10.
4. Válido se o DV é igual à posição 4.

Usa o mapa M10 (acima).

**A4. DV geral de arrecadação, mod 11 (identificador 8 e 9), R9.**

1. Pegue as 43 posições que não são a 4.
2. Da direita para a esquerda, multiplique por 2, 3, ..., 9 e recomece em 2 (pesos cíclicos 2 a 9).
3. s = soma. r = s mod 11.
4. DV = 0 se r = 0 ou r = 1; senão DV = 11 - r.
5. Válido se o DV é igual à posição 4.

Mapa M11-A (arrecadação): linha de restos, linha de DV.

| r = s mod 11 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| DV | 0 | 0 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 |

Os dois mapas mod 11 (M11-B e M11-A) diferem só em r = 0 e r = 1: o bancário dá 1 e o de arrecadação dá 0. Não reutilize uma rotina para os dois.

**A5. Fator de vencimento (só `getInfo` e `generate`), R13.**

1. dias = número de dias entre 07/10/1997 e a data de vencimento.
2. fator = ((dias - 1000) mod 9000) + 1000. O resultado fica entre 1000 e 9999.
3. O fator repete a cada 9000 dias (cerca de 24,6 anos). Sem data de referência, ele não diz a data (ponto em aberto 9).

**A6. LD bancária para código de barras (mapa de campos), R6.**

Entrada: 47 dígitos L1 a L47, sem separadores.

1. Campo 1 = L1 a L10 (L10 é DV1). Campo 2 = L11 a L21 (L21 é DV2). Campo 3 = L22 a L32 (L32 é DV3). Campo 4 = L33 (DAC). Campo 5 = L34 a L47.
2. Código de barras = L1 a L4, L33, L34 a L47, L5 a L9, L11 a L20, L22 a L31. Ordem: posições 1-4, 5 (DAC), 6-19, 20-24, 25-34, 35-44.
3. Aplique R4 ao código de barras montado e confira R5 nos campos 1 a 3.

**A7. LD de arrecadação para código de barras, R10.**

1. Entrada: 48 dígitos. Bloco k = 12 dígitos: 11 de dados e 1 de DV. Blocos 1 a 4.
2. Código de barras = os 11 dígitos de dados de cada bloco, em ordem (44 dígitos).
3. Confira o DV de cada bloco com o módulo do identificador (posição 3, R8) e confira R9 no código de barras.

### Casos de borda

- `""` e `"   "`: `false` (R1). Convenção.
- `"00196.100000000123450000001234567890123456789"`: ponto dentro do código de barras. Aceito como se não houvesse ponto (R2). Convenção.
- LD bancária com `-` no lugar de `.` (ex.: `00190-00009 ...`): aceita (R2). Convenção.
- Letras, maiúsculas ou minúsculas: `false` (R2).
- Dígitos de largura total (ex.: `０`): `false` (C-NORM-4).
- 43, 46, 49 ou 50 dígitos: `false` (R1).
- 44 zeros: `false`. r = 0, DAC esperado 1, posição 5 é 0 (R4).
- 44 oitos: `false`. Primeiro dígito 8, identificador 8 (mod 11). DV geral esperado 5, posição 4 é 8 (R9).
- Código de barras que começa com 8 com identificador de 0 a 5: `false` (R8; convenção até a fonte dizer o contrário).
- LD de 48 dígitos que não começa com 8: `false` (R3).
- LD bancária com DV de campo errado (um só): `false` (R5). O código de barras montado a partir dela passa em R4 e em R5. Ver ponto em aberto 1.
- DAC bancário com r = 0 (dá 1) e com r = 1 (também dá 1): ver exemplos.
- Fator 0000 (sem vencimento) e Situação 2 (moeda 0): `isValid` aceita se os DVs conferem (R12). Ver ponto em aberto 11.
- Mais de 256 caracteres: `false` (C-NORM-8).

## Exemplos

Todos os exemplos foram conferidos com `python3 -I`. Cada linha do bloco "derivado" é contas nossas sobre as regras acima; não é fonte.

| Entrada | Função | Resultado | Regras | Tipo de caso | Fonte |
|---|---|---|---|---|---|
| `00196100000000123450000001234567890123456789` | isValid | true | R1, R3, R4 (DAC 6) | secondary | `dr-a14` linhas 440-443 (impresso) |
| `00190.00009 01234.567897 01234.567897 6 10000000012345` | isValid | true | R1, R2, R5, R6 | secondary | `dr-a14` linhas 440-442 (LD impressa do exemplo acima); campos: DV1 9, DV2 7, DV3 7, DAC 6 |
| `00190000090123456789701234567897610000000012345` | isValid | true | R1, R2 (sem máscara) | convention | C-NORM-3 |
| `34191999900000000001091234567851234567890000` | isValid | true | R4 (r = 0, DAC 1) | secondary | `dr-a14` linhas 442-443 (impresso, "caso r=0 → DAC=1") |
| `00191100000000123450000001234567890123456787` | isValid | true | R4 (r = 1, DAC 1) | derived | Nossa conta: posição 44 escolhida para dar r = 1 |
| `00190.00009 01234.567897 01234.567871 1 10000000012345` | isValid | true | R5, R6 | derived | LD do exemplo anterior |
| `00197100000000123450000001234567890123456789` | isValid | false | R4 (DAC 7, esperado 6) | derived | Exemplo impresso com o DAC trocado |
| `00190.00009 01234.567898 01234.567897 6 10000000012345` | isValid | false | R5 (DV2 8, esperado 7) | derived | LD impressa com só o DV2 trocado |
| `00000000000000000000000000000000000000000000` | isValid | false | R4 (DAC esperado 1, é 0) | derived | 44 zeros |
| `84670000001435900240200240500024384221010811` | isValid | true | R7, R8 (id 6), R9 (DV 7), R10 | secondary | `dr-a14` linhas 449-451 (impresso) |
| `84670000001-7 43590024020-9 02405000243-5 84221010811-9` | isValid | true | R10, R11 | secondary | `dr-a14` linhas 451-452 (LD impressa) |
| `85880000002500000642026122000000000000123456` | isValid | true | R7, R8 (id 8), R9 (mod 11, DV 8) | secondary | `dr-a14` linhas 451-453 (impresso; nota 17, `unknown_url`) |
| `85880000002-4 50000064202-0 61220000000-6 00000123456-0` | isValid | true | R10, R11 | secondary | `dr-a14` linhas 452-453 (LD impressa) |
| `84750000001435900240200240500024384221010811` | isValid | true | R8 (id 7, mod 10), R9 | derived | Exemplo de id 6 com id 7 e DV geral recalculado |
| `85960000002500000642026122000000000000123456` | isValid | true | R8 (id 9, mod 11), R9 | derived | Exemplo de id 8 com id 9 e DV geral recalculado |
| `85800005002500000642026122000000000000123456` | isValid | true | R9 (mod 11, r = 0, DV 0) | derived | Nossa conta: posições 5-8 escolhidas para dar r = 0 |
| `85800007002500000642026122000000000000123456` | isValid | true | R9 (mod 11, r = 1, DV 0) | derived | Nossa conta: posições 5-8 escolhidas para dar r = 1 |
| `84370000001435900240200240500024384221010811` | isValid | false | R8 (id 3, fora de 6 a 9) | derived | Exemplo de id 6 com identificador 3 |
| `84670000001-7 43590024020-9 02405000243-6 84221010811-9` | isValid | false | R10 (DV do bloco 3) | derived | LD impressa com só o DV do bloco 3 trocado |
| `21/02/2025` (data) → fator 9999 | getInfo, generate | 9999 | R13 | secondary | `dr-a14` linhas 431-433 (impresso) |
| `22/02/2025` (data) → fator 1000 | getInfo, generate | 1000 | R13 | secondary | `dr-a14` linhas 431-433 (impresso) |
| `20/12/2026` (data) → fator 1666 | getInfo, generate | 1666 | R13 | secondary | `dr-a14` linha 433 (impresso) |
| `20/01/2027` (data) → fator 1697 | getInfo, generate | 1697 | R13 | secondary | `dr-a14` linha 433 (impresso) |

Ida e volta (C-SIG-3): vale para as formas em que `parse` tem sucesso. Ver ponto em aberto 1: uma LD com DV de campo errado não passa.

## Pontos em aberto

1. **Conflito com C-SIG-3 nas formas LD (decisão do Pietro).** A LD bancária ou de arrecadação com DV de campo errado vira código de barras que passa em `isValid`, se `parse` só olhar a forma (C-SIG-2). Então `isValid(x) == isValid(parse(x))` falha. Duas saídas: (a) `parse` aceita LD, mas confere os DVs de campo e dá `invalid_input` quando falham (exceção a C-SIG-2 só para boleto); (b) `parse` aceita só o código de barras de 44 dígitos e dá `invalid_input` para LD (a propriedade vale só onde `parse` tem sucesso). Recomendo (b): mantém C-SIG-2. Não mudei convenção.
2. **Forma canônica (decisão do Pietro).** Proposta: código de barras de 44 dígitos. Alternativa: LD bancária ou de arrecadação, o que obriga a calcular os DVs de campo.
3. **Identificadores 0 a 5 e primeiro dígito 8.** O relatório só dá 6, 7, 8 e 9. Hoje rejeitamos 0 a 5 (convenção). Confirmar no layout de arrecadação. Também: despachar pelo primeiro dígito 8 supõe que nenhum código de banco (COMPE, 3 dígitos) começa com 8. Confirmar em `ParticipantesSTR.csv` (`bcb-participantes-str`, lido na Fase 1, não está neste repositório).
4. **Pesos de arrecadação (R11).** O relatório não diz os pesos de arrecadação. Usamos os do bancário, e os dois exemplos impressos batem. Precisa do texto do layout (`febraban-arrecadacao-v8`, não lido).
5. **Qual documento é o layout de arrecadação.** `febraban-arrecadacao-v8` não tem URL em `sources.json`. O texto do relatório cita a nota 24 para este layout, mas a lista de referências dá o arquivo FEBRABAN na nota 93: "Layout - Código de Barras - Versão 8 - 11_05_2026", o mesmo de `sources-5` linha 053. Confirmar se é o layout de arrecadação e não o do código de barras bancário. A nota 24 não serve como fonte deste layout.
6. **Texto do layout bancário.** `febraban-fb-0061-2021` não foi lido (`sources-5` linha 052). As regras bancárias dependem só de `dr-a14`. O mapa de campos (R6) tem só o exemplo impresso como prova.
7. **Data da Carta-Circular 2.926/2000.** 24/07/2000 no texto do relatório (linha 428) e na busca; 25/07/2000 na nota 90 e no metadado do PDF. Adicionar `bcb-cc-2926-2000` a `sources.json` depois de ler o PDF.
8. **Exemplos sem fonte acessível.** A nota 17 do relatório (`unknown_url`) é a fonte citada para a regra de DAC e para os exemplos de arrecadação. Esses exemplos são `secondary` só porque o relatório os imprime. Precisamos de uma cópia do layout para confirmar.
9. **Fator e getInfo (fase seguinte).** O fator repete a cada 9000 dias (cerca de 24,6 anos), então não dá uma data sozinho. `getInfo` precisa de data de referência ou devolve só o fator. Também em aberto: fator 0000 (sem vencimento), datas antes de 07/10/1997 e a forma de `generate` (opções). Nenhum deles está nas fontes.
10. **Fonte do reinício do fator.** Além do texto do relatório, a data de 22/02/2025 só aparece no blog Kmee (nota 5). Propor `kmee-fator-2025` em `sources.json` como Tier 2, status report.
11. **Situação 2.** O relatório (Tier 2, nota 24) diz que a Situação 2 usa código 988, moeda 0 e ISPB de 8 dígitos no campo 5. Não lido. `isValid` só fica igual se os DVs da Situação 2 forem os mesmos, e o relatório não diz isso. Confirmar.
12. **D9 "5/5".** A contagem do relatório cobre o fator (3 exemplos) e o DAC bancário (2 exemplos). Não cobre a LD nem a arrecadação. Os exemplos de arrecadação não estavam no `deep-research-vectors.py`.
