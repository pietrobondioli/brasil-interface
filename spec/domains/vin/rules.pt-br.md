# Número de Identificação do Veículo (`vin`)

> Catálogo (gerado, não editar): família `vehicles` · `vin.isValid` (consensus, unconfirmed, ainda sem contrato)

> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O VIN (chassi, para o Contran) é o número de 17 caracteres que identifica um veículo. Ele tem três seções: WMI (posições 1 a 3, o fabricante), VDS (4 a 9, a descrição do veículo) e VIS (10 a 17, a sequência de produção). A posição 10 é o código do ano-modelo. A Resolução CONTRAN 968/2022 define o número. A norma técnica de gravação é a ABNT NBR 6066:2022, que é paga e não foi lida. A ISO 3779 é a base dela. O dígito verificador da posição 9 não é exigido no Brasil. Ele só é conferido no modo `strict`, que é opcional (DEC-65).

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `res-contran-968-2022` | Resolução CONTRAN 968, de 20 de junho de 2022 (VIN) | 1 | Art. 3º, I (17 caracteres); art. 5º, §3º (posição 10, ano-modelo, pela NBR 6066:2022); art. 5º, §4º (ano-modelo e ano de fabricação); Anexo, item 3.1.3 (posição 10) | read | Texto lido no PDF arquivado. O texto não traz regra de dígito verificador nem a tabela de códigos de ano, que estão na NBR 6066:2022 (paga, não lida) |
| `dr-a10` | Compilação secundária de pesquisa (dez. 2026), seção A10 (placas e VIN) | 2 | Seção A10: pesos da ISO 3779 (8,7,6,5,4,3,2,10,0,9,8,7,6,5,4,3,2), mod 11, 10 → X; alfabeto sem I, O e Q; posição 9 sem regra no Brasil | read | Cita a ISO 3779, mas não reproduz o texto. Conferida por consistência interna, não como autoridade |

O que as fontes **não** resolvem: a tabela de códigos de ano (R4), a tabela de transliteração dos caracteres para o cálculo do dígito (R8), e o texto da ISO 3779. R4 e R8 são nossa leitura, marcadas como `unconfirmed`.

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `vin.isValid` | predicate | `(value: string, options?) -> bool` | `mode` (`permissive` padrão, ou `strict`) | `invalid_argument` (só para `mode` errado); nenhum para o valor (retorna `false`) |

## Normalização

- Valem C-NORM-1, C-NORM-2, C-NORM-4, C-NORM-5, C-NORM-7 e C-NORM-8.
- Separadores (C-NORM-3): só o espaço ASCII. Hífen, ponto e barra são inválidos. O art. 5º, §2º, da Resolução permite "divisores ou caracteres especiais" na gravação, mas não diz quais. Por isso só o espaço é aceito (ver Pontos em aberto).
- Caixa (C-NORM-5): letras ASCII `a`-`z` viram maiúsculas.
- Alfabeto: `A`-`H`, `J`-`N`, `P`, `R`-`Z` e `0`-`9`. I, O e Q não entram (`vin.R2`).
- Tamanho: exatamente 17 caracteres depois da normalização (`vin.R1`). Sem preenchimento (C-NORM-7).
- Forma canônica: 17 caracteres, maiúsculas, sem espaços. Exemplo: `1HGCM82633A004352`.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `vin.R1` | Depois da normalização, o VIN tem 17 caracteres | isValid | `res-contran-968-2022` (art. 3º, I: "combinação de 17 caracteres") | official | read |
| `vin.R2` | Os caracteres são `A`-`H`, `J`-`N`, `P`, `R`-`Z` e `0`-`9`. As letras I, O e Q não são usadas | isValid | `dr-a10` (seção A10, citando a ISO 3779, que exclui I, O e Q); NBR 6066:2022 não lida | consensus | cited |
| `vin.R3` | A 10.ª posição é o código do ano-modelo, e pode ser alfanumérica (art. 5º, §3º; Anexo, item 3.1.3). A biblioteca não confere o código com o ano de fabricação, porque a entrada não traz esse ano (art. 5º, §4º) | isValid | `res-contran-968-2022` (art. 5º, §§3º e 4º; Anexo, 3.1.3) | official | read |
| `vin.R4` | Os códigos de ano aceitos na 10.ª posição são `A`-`H`, `J`-`N`, `P`, `R`-`Y` e `1`-`9` (30 códigos). U, Z e 0 não são códigos de ano. Leitura nossa da tabela da ISO 3779. A NBR 6066:2022 não foi lida | isValid | Nenhuma fonte lida traz a tabela. Leitura nossa de ISO 3779 (citada por `dr-a10`) | consensus | unconfirmed |
| `vin.R5` | Modo `permissive` (padrão): `isValid` devolve `true` quando R1 a R4 valem, sem checar a 9.ª posição. Caso contrário devolve `false` | isValid | DEC-65; C-MODE-1; R9 | convention | n/a |
| `vin.R6` | Modo `strict`: além de R1 a R4, a 9.ª posição tem de ser igual ao dígito de R7. Se não bater, devolve `false` | isValid | `dr-a10` (seção A10: pesos e regra do X, citando a ISO 3779); DEC-65 | consensus | cited |
| `vin.R7` | Dígito de R6. Cada caractere vira um valor (R8) e é multiplicado pelo peso da sua posição. Pesos: 8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2 (posições 1 a 17). S = soma. r = S mod 11. Dígito = `X` se r = 10, senão r. A posição 9 tem peso 0, então não entra na soma | isValid (strict) | `dr-a10` (seção A10: pesos, mod 11, `X`) | consensus | cited |
| `vin.R8` | Valor de cada caractere: dígitos valem o próprio número. Letras: A1 B2 C3 D4 E5 F6 G7 H8 J1 K2 L3 M4 N5 P7 R9 S2 T3 U4 V5 W6 X7 Y8 Z9 | isValid (strict) | Nenhuma fonte lida traz a tabela. Leitura nossa de ISO 3779 | consensus | unconfirmed |
| `vin.R9` | A 9.ª posição não é conferida no modo `permissive`. O texto lido da Resolução não exige dígito verificador | isValid | `res-contran-968-2022` (sem regra de dígito no texto lido); `dr-a10` (seção A10: "não exige dígito verificador na 9.ª posição") | convention | n/a |

Exemplo trabalhado (`1HGCM82633A004352`, o modo `strict`). A posição 9 é `3`, e o dígito calculado também é `3`:

| Posição | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Caractere | 1 | H | G | C | M | 8 | 2 | 6 | 3 | 3 | A | 0 | 0 | 4 | 3 | 5 | 2 |
| Valor (R8) | 1 | 8 | 7 | 3 | 4 | 8 | 2 | 6 | 3 | 3 | 1 | 0 | 0 | 4 | 3 | 5 | 2 |
| Peso (R7) | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 10 | 0 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 |
| Produto | 8 | 56 | 42 | 15 | 16 | 24 | 4 | 60 | 0 | 27 | 8 | 0 | 0 | 20 | 12 | 15 | 4 |

- S = soma dos produtos = 311. Posição 9 entra com produto 0.
- r = 311 mod 11 = 3. Dígito = 3, que é igual à posição 9 real. Vale R6.
- Em `permissive`, o mesmo VIN também é válido (R5), porque a posição 9 não é conferida.

## Casos de borda

- `""` e `"   "`: `isValid` false (R1). Convenção.
- `"1HGCM826 33A004352"` (espaço no meio): válido. O espaço é separador (C-NORM-3).
- `"1hgcm82633a004352"`: válido. A caixa vira maiúscula (C-NORM-5).
- `"1HGCM82633A00435"` (16 caracteres) e `"1HGCM82633A0043522"` (18): inválidos (R1). Sem preenchimento.
- `"1HGCM82633A0O4352"`: inválido (R2). A letra `O` não entra no alfabeto do VIN.
- `"1HGCM8263UA004352"`: inválido (R4). A posição 10 é `U`, que não é código de ano.
- `"1HGCM82633A004353"`: válido em `permissive` (R5), e inválido em `strict` (R6). A posição 9 é `3`, mas o dígito calculado é `5` (soma 313).
- `"1M8GDM9AXKP042788"`: válido em `strict`. A soma dá resto 10, e o dígito calculado é `X`, que é igual à posição 9.
- `mode: "loose"`: `invalid_argument` com `field: "mode"` (C-OPT-2). Não é `false`.
- Valor com mais de 256 caracteres: `isValid` false sem mais trabalho (C-NORM-8).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `1HGCM82633A004352` | isValid (permissive) | true | R1-R5, R9 | derived | calculado de R1 a R5 |
| `1HGCM82633A004352` | isValid (strict) | true | R1-R7 | derived | soma 311, resto 3, dígito 3 |
| `1HGCM82633A004353` | isValid (permissive) | true | R1-R5 | derived | posição 9 não é conferida |
| `1HGCM82633A004353` | isValid (strict) | false | R6, R7 | derived | dígito deveria ser 5 |
| `1M8GDM9AXKP042788` | isValid (strict) | true | R6, R7 | derived | resto 10, dígito `X` |
| `1HGCM8263UA004352` | isValid | false | R4 | derived | posição 10 é `U` |
| `1HGCM82633A0O4352` | isValid | false | R2 | derived | letra `O` |
| `1HGCM82633A00435` | isValid | false | R1 | derived | 16 caracteres |
| `1HGCM82633A004352` | isValid (mode: "loose") | erro `invalid_argument` | C-OPT-2; C-MODE-1 | convention | opção desconhecida |

## Pontos em aberto

1. **NBR 6066:2022 não lida** (R4). A tabela de códigos de ano é nossa leitura de ISO 3779. Próximo passo: ler a NBR 6066:2022 ou a ISO 3779, ou manter R4 como `unconfirmed`.
2. **Transliteração da ISO 3779** (R8). A tabela é nossa leitura. Sem a norma lida, o modo `strict` tem proveniência `consensus` com status `unconfirmed`.
3. **Divisores de gravação** (art. 5º, §2º). A Resolução permite divisores, mas não diz quais. Só o espaço é aceito. Próximo passo: achar a lista na NBR 6066:2022.
4. **Ano de fabricação** (art. 5º, §4º). A biblioteca não recebe o ano de fabricação, então não confere se o ano-modelo está a um ano do fabrico.
5. **Faixas brasileiras de WMI** (`dr-a10`: 9A a 9E, 91 a 90). Não são conferidas. Fora do escopo desta função.
