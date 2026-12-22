# Número de Identificação do Veículo (`vin`)

> Catálogo (gerado, não editar): família `vehicles` · `vin.isValid` (consensus, read)

> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O VIN (chassi, para o Contran) é o número de 17 caracteres que identifica um veículo. Ele tem três seções: WMI (posições 1 a 3, o fabricante), VDS (4 a 9, a descrição do veículo) e VIS (10 a 17, a sequência de produção). A posição 10 é o código do ano-modelo. A Resolução CONTRAN 968/2022 define o número. A norma técnica de gravação é a ABNT NBR 6066:2022, que é paga e não foi lida. A ISO 3779 é a base dela, também paga e não lida. O dígito verificador da posição 9 não é exigido no Brasil. Ele só é conferido no modo `strict`, que é opcional (DEC-65).

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `res-contran-968-2022` | Resolução CONTRAN 968, de 20 de junho de 2022 (VIN) | 1 | Art. 3º, I (17 caracteres); art. 5º, §3º (posição 10 pela NBR 6066:2022); art. 5º, §4º; Anexo, item 3.1.3 | read | Texto lido no PDF arquivado. Não traz a tabela de códigos de ano nem a de transliteração |
| `dr-a10` | Compilação secundária de pesquisa (dez. 2026), seção A10 (placas e VIN) | 2 | Seção A10: pesos da ISO 3779, mod 11, X; alfabeto sem I, O e Q | read | Cita a ISO 3779, mas não reproduz o texto |
| `wikipedia-vin` | Wikipedia, "Vehicle identification number" (en) | 3 | "Transliterating the numbers" (tabela de valores); "Weights used in calculation" (tabela de pesos); "Model year encoding"; "Worked example"; exemplos de VIN | read | Descrição pública. Não é a ISO 3779 nem a NBR 6066. Fonte dos valores de R2, R4, R6, R7 e R8 |
| `iso-3779` | ISO 3779:2009 (norma paga) | 2 | Não lida | unconfirmed | Não lida. Citada só por `dr-a10` |
| `abnt-nbr-6066-2022` | ABNT NBR 6066:2022 (norma paga) | 2 | Não lida | unconfirmed | Não lida. Citada pela Resolução CONTRAN 968/2022, art. 5º, §3º |

O que as fontes **não** resolvem: o texto da ISO 3779 e da NBR 6066 não foi lido. Por isso as regras de código de ano (R4) e de transliteração (R8) vêm da descrição pública da Wikipedia, e a norma fica como não lida. A Wikipedia traz a tabela de transliteração, a de pesos e o exemplo trabalhado, e a regra de código de ano. Os exemplos de VIN usados como vetores também vêm dela.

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
- Forma canônica: 17 caracteres, maiúsculas, sem espaços. Exemplo: `1M8GDM9AXKP042788`.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `vin.R1` | Depois da normalização, o VIN tem 17 caracteres | isValid | `res-contran-968-2022` (art. 3º, I: "combinação de 17 caracteres") | official | read |
| `vin.R2` | Os caracteres são `A`-`H`, `J`-`N`, `P`, `R`-`Z` e `0`-`9`. As letras I, O e Q não são usadas | isValid | `wikipedia-vin` ("I, O, and Q are not allowed in a valid VIN"); `dr-a10` (A10, citando a ISO 3779); `iso-3779` (não lida) | consensus | read; ISO não lida |
| `vin.R3` | A 10.ª posição é o código do ano-modelo, e pode ser alfanumérica (art. 5º, §3º; Anexo, item 3.1.3). A biblioteca não confere o código com o ano de fabricação, porque a entrada não traz esse ano (art. 5º, §4º) | isValid | `res-contran-968-2022` (art. 5º, §§3º e 4º; Anexo, 3.1.3) | official | read |
| `vin.R4` | Os códigos de ano aceitos na 10.ª posição são `A`-`H`, `J`-`N`, `P`, `R`-`T`, `V`-`Y` e `1`-`9` (30 códigos). U, Z e 0 não são códigos de ano | isValid | `wikipedia-vin` ("Model year encoding": U, Z e 0 não são usados para o ano); `abnt-nbr-6066-2022` (não lida) | consensus | read; NBR não lida |
| `vin.R5` | Modo `permissive` (padrão): `isValid` devolve `true` quando R1 a R4 valem, sem checar a 9.ª posição. Caso contrário devolve `false` | isValid | DEC-65; C-MODE-1; R9 | convention | n/a |
| `vin.R6` | Modo `strict`: além de R1 a R4, a 9.ª posição tem de ser igual ao dígito de R7. Se não bater, devolve `false` | isValid | `wikipedia-vin` ("North American check digits"; "Check-digit calculation"); `dr-a10` (A10: pesos e regra do X); DEC-65 | consensus | read |
| `vin.R7` | Dígito de R6. Cada caractere vira um valor (R8) e é multiplicado pelo peso da sua posição. Pesos: 8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2 (posições 1 a 17). S = soma. r = S mod 11. Dígito = `X` se r = 10, senão r. A posição 9 tem peso 0, então não entra na soma | isValid (strict) | `wikipedia-vin` ("Weight factor table"; exemplo trabalhado); `dr-a10` | consensus | read |
| `vin.R8` | Valor de cada caractere: dígitos valem o próprio número. Letras: A1 B2 C3 D4 E5 F6 G7 H8 J1 K2 L3 M4 N5 P7 R9 S2 T3 U4 V5 W6 X7 Y8 Z9 | isValid (strict) | `wikipedia-vin` ("Transliterating the numbers": tabela; "S is 2, and not 1"); `abnt-nbr-6066-2022` (não lida) | consensus | read; NBR não lida |
| `vin.R9` | A 9.ª posição não é conferida no modo `permissive`. O texto lido da Resolução não exige dígito verificador | isValid | `res-contran-968-2022` (sem regra de dígito no texto lido); `dr-a10` (A10: "não exige dígito verificador na 9.ª posição") | convention | n/a |

Exemplo trabalhado (`1M8GDM9AXKP042788`, modo `strict`). A Wikipedia traz o exemplo como `1M8GDM9A_KP042788`, com o dígito a calcular. O cálculo dá X:

| Posição | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Caractere | 1 | M | 8 | G | D | M | 9 | A | X | K | P | 0 | 4 | 2 | 7 | 8 | 8 |
| Valor (R8) | 1 | 4 | 8 | 7 | 4 | 4 | 9 | 1 | 7 | 2 | 7 | 0 | 4 | 2 | 7 | 8 | 8 |
| Peso (R7) | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 10 | 0 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 |
| Produto | 8 | 28 | 48 | 35 | 16 | 12 | 18 | 10 | 0 | 18 | 56 | 0 | 24 | 10 | 28 | 24 | 16 |

- S = soma dos produtos = 351. Posição 9 entra com produto 0.
- r = 351 mod 11 = 10. Dígito = X, igual à posição 9 real. Vale R6.
- Em `permissive`, o mesmo VIN também é válido (R5), porque a posição 9 não é conferida.

## Casos de borda

- `"1m8gdm9axkp042788"`: válido em `strict`. A caixa é normalizada (C-NORM-5).
- `"1M8GDM9A XKP042788"`: válido em `strict`. O espaço é separador (C-NORM-3, convenção).
- `"1M8GDM9A0KP042788"`: válido em `permissive`, inválido em `strict`. A posição 9 errada não é conferida no modo padrão (R5, R6).
- `"SGZCZ43D13S812715"`: válido em `permissive` (R5), inválido em `strict`. O `S` vale 2, não 1 (R8). A Wikipedia diz que o VIN é incorreto.
- `"WP0ZZZ99ZTS392124"` e `"KLATF08Y1VB363636"`: válidos em `permissive` (R1, R4). Em `strict` são inválidos. A Wikipedia diz que não passam na verificação do dígito norte-americano (R6). Não são VINs norte-americanos, então a falha em `strict` não prova erro de R8.
- `"1M8GDM9AXUP042788"`: inválido (R4). `U` não é código de ano.
- `"1M8GDM9AIKP042788"`: inválido (R2). `I` não é usado.
- `"1M8GDM9AXKP04278"` (16 caracteres): inválido (R1).
- Modo desconhecido (`mode` = `"loose"`): erro `invalid_argument`.

## Exemplos

Os vetores vêm da Wikipedia, salvo onde está dito que são derivados.

| Entrada | Modo | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `5GZCZ43D13S812715` | permissive | true | R1, R2, R4, R5, R8 | secondary | Wikipedia, "valid VINs 5GZCZ43D13S812715" |
| `5GZCZ43D13S812715` | strict | true | R6, R7, R8 | secondary | Wikipedia, "correct with leading five" |
| `SGZCZ43D13S812715` | strict | false | R6, R8 | secondary | Wikipedia, "incorrect with leading character S" |
| `SGZCZ43D13S812715` | permissive | true | R5, R8 | derived | passa em R1 a R4 |
| `1M8GDM9AXKP042788` | strict | true | R6, R7, R8 | secondary | Wikipedia, exemplo trabalhado (X) |
| `WP0ZZZ99ZTS392124` | permissive | true | R1, R3, R4, R5 | secondary | Wikipedia, imagem Porsche |
| `WP0ZZZ99ZTS392124` | strict | false | R6 | secondary | Wikipedia, "do not pass the North American check-digit" |
| `KLATF08Y1VB363636` | permissive | true | R1, R4, R5 | secondary | Wikipedia, imagem GM-T |
| `KLATF08Y1VB363636` | strict | false | R6 | secondary | Wikipedia, "do not pass the North American check-digit" |
| `1M8GDM9A0KP042788` | permissive | true | R5 | derived | posição 9 trocada |
| `1M8GDM9A0KP042788` | strict | false | R6 | derived | posição 9 trocada |
| `1M8GDM9AXKP04278` | permissive | false | R1 | derived | 16 caracteres |
| `1M8GDM9AIKP042788` | permissive | false | R2 | derived | letra I |
| `1M8GDM9AXUP042788` | permissive | false | R4 | derived | código de ano U |
| `1m8gdm9axkp042788` | strict | true | R1, R6 | convention | C-NORM-5 |
| `1M8GDM9A XKP042788` | strict | true | R6 | convention | C-NORM-3 |
| `1M8GDM9AXKP042788` | loose | erro `invalid_argument` | R5 | convention | modo desconhecido |

## Pontos em aberto

1. **ISO 3779 e NBR 6066:2022 não lidas.** São normas pagas. Enquanto não forem lidas, R2, R4 e R8 dependem da descrição pública da Wikipedia e da citação em `dr-a10`.
2. **Dígito da 9.ª posição** (DEC-65). Pela descrição pública (Wikipedia), o dígito é exigido na América do Norte e na China, mas não na Europa. A biblioteca confere o dígito só em `strict`, e ali vale para qualquer origem.
3. **Separadores.** Só o espaço é aceito. A Resolução permite "divisores ou caracteres especiais" na gravação sem dizer quais, então a recusa de outros separadores é convenção.
4. **Ano de fabricação.** A entrada não traz o ano de fabricação, então o código da 10.ª posição não é conferido com ele (R3).
