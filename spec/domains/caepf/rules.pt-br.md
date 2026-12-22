# CAEPF (`caepf`)

> Catálogo (gerado, não editar): família `check-digit-documents` · `caepf.format` (consensus, cited, ainda sem contrato), `caepf.isValid` (consensus, cited, ainda sem contrato), `caepf.parse` (consensus, cited, ainda sem contrato)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O CAEPF (Cadastro de Atividade Econômica da Pessoa Física) é o cadastro da Receita Federal com as atividades econômicas de pessoa física dispensada de CNPJ (IN RFB 1.828/2018, art. 2). Substituiu o CEI para pessoas físicas (IN RFB 1.828/2018, art. 1, e a regra de coexistência do art. 23). Cada número de CAEPF tem 14 dígitos, exibidos como `XXX.XXX.XXX/XXX-XX`, e está vinculado a um único CPF (art. 10). Uma pessoa física pode ter mais de um CAEPF (art. 9).

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `in-rfb-1828-2018` | IN RFB 1.828/2018 (CAEPF), alterada pela IN RFB 1.907/2019 | 1 | art. 2, 9, 10 | read | Texto lido na renderização do navegador da página de normas da Receita. Não traz formato de número nem regra de dígito verificador. Art. 10: um CPF por CAEPF. Não sustenta o deslocamento `+12 mod 100` de `dr-a8` |
| `dr-a8` | Compilação secundária de pesquisa (dez. 2026), seção A8 (CAEPF, CEI, CNO) | 2 | Seção A8, parte CAEPF | cited | Traz os dois passos do dígito verificador e o deslocamento, com três exemplos verificados. Consenso de Tier 2. Conferida por consistência interna, não como autoridade |

O que as fontes **não** resolvem: nenhum texto de Tier 1 que lemos informa o formato do número, os pesos do dígito verificador ou o deslocamento. Todo algoritmo aqui é o consenso de Tier 2 de `dr-a8` (DEC-60). O rótulo `official` espera um texto da Receita que os informe.

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `caepf.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |
| `caepf.format` | format | `(value: string) -> string` | nenhuma | `invalid_input` |
| `caepf.parse` | parse | `(value: string) -> string` | nenhuma | `invalid_input` |

## Normalização

- Valem C-NORM-1, C-NORM-4, C-NORM-6 e C-NORM-7. C-NORM-5 não se aplica (só dígitos).
- Separadores (C-NORM-3): `.`, `/`, `-` e espaço ASCII, em qualquer posição, quantas vezes for.
- Alfabeto: somente dígitos ASCII `0`-`9`. Sem letras.
- Tamanho: exatamente 14 após a normalização. Sem preenchimento.
- Forma canônica: 14 dígitos, `12345678900100`.
- Máscara de exibição: `XXX.XXX.XXX/XXX-XX`, com `X` representando um dígito.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `caepf.R1` | Depois da normalização, o valor tem exatamente 14 dígitos ASCII | all | `dr-a8` (A8, CAEPF 14 dígitos); C-NORM-7 | consensus | cited |
| `caepf.R2` | Os separadores são `.`, `/`, `-` e espaço, em qualquer posição. Qualquer outro caractere torna o valor inválido | all | C-NORM-3, C-NORM-4 | convention | n/a |
| `caepf.R3` | As posições 1-9 são os nove dígitos-base de um CPF. Os dígitos verificadores do CPF não fazem parte do CAEPF e não são conferidos. As posições 10-12 são uma sequência e não são conferidas | none | `in-rfb-1828-2018` art. 10; `dr-a8` (A8) | consensus | cited |
| `caepf.R4` | DV1: pesos 6,7,8,9,2,3,4,5,6,7,8,9 nas posições 1-12; s1 = Σ; r1 = s1 mod 11; dv1 = 0 se r1 = 10, senão r1 | isValid | `dr-a8` (A8, primeiro passo) | consensus | cited |
| `caepf.R5` | DV2: pesos 5,6,7,8,9,2,3,4,5,6,7,8,9 nas posições 1-12 seguidas de dv1; s2 = Σ; r2 = s2 mod 11; dv2 = 0 se r2 = 10, senão r2 | isValid | `dr-a8` (A8, segundo passo) | consensus | cited |
| `caepf.R6` | As posições 13-14 são os dois dígitos de (dv1 × 10 + dv2 + 12) mod 100. O deslocamento `+ 12` consta só em `dr-a8` | isValid | `dr-a8` (A8, passo final) | consensus | cited |
| `caepf.R7` | `format` devolve `XXX.XXX.XXX/XXX-XX` a partir de um valor que satisfaz R1 e R2. Não confere R4 a R6 (C-SIG-2) | format | `dr-a8` (A8, máscara); C-SIG-2 | consensus | cited |
| `caepf.R8` | `parse` devolve a forma canônica de um valor que satisfaz R1 e R2. Não confere R4 a R6 | parse | C-NORM-6, C-SIG-2 | convention | n/a |

Tabela de restos para R4 e R5 (nenhum padrão é presumido):

| r = s mod 11 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| dv | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 0 |

Exemplo trabalhado (`123.456.789/001-00`, de `dr-a8`):

- R4: 1·6 + 2·7 + 3·8 + 4·9 + 5·2 + 6·3 + 7·4 + 8·5 + 9·6 + 0·7 + 0·8 + 1·9 = 239. r1 = 239 mod 11 = 8. dv1 = 8.
- R5: as posições 1-12 são `123456789001`, depois dv1 = 8. s2 = 305, r2 = 8, dv2 = 8.
- R6: (8 · 10 + 8 + 12) mod 100 = 100 mod 100 = 0. As posições 13-14 são `00`: válido.

## Casos de borda

- `""` e `"   "`: `isValid` false; `format` e `parse` geram `invalid_input` (R1). Convenção.
- `"123.456.789/001-00"`, `"12345678900100"`, `" 123 456 789 001 00 "`: todos normalizam para `12345678900100` e são válidos (R2, R4 a R6).
- Separador em qualquer posição é aceito, então `"123.456.789/001-00"` e `"123456789-0010/0"` (em lugares trocados) normalizam do mesmo jeito (R2). Convenção, C-NORM-3.
- `"123_456_789_001_00"` ou qualquer outro caractere fora do conjunto de separadores: inválido (R2). Convenção.
- `"1234567890010"` (13 dígitos) e `"123456789001000"` (15 dígitos): inválidos (R1). Sem preenchimento, sem corte.
- `"１２３４５６７８９００１００"` (dígitos de largura cheia) ou dígitos arábico-indianos: inválidos (C-NORM-4).
- `"12345678900101"`: dígito verificador errado. `isValid` false (R6). `format` ainda devolve `123.456.789/001-01` (R7), só forma.
- `"00000000000616"`: r1 = 10, então dv1 = 0 (R4). Válido. O ramo `r = 10` é o único em que a regra dá 0.
- `"00000000001842"`: r2 = 10, então dv2 = 0 (R5). Válido.
- `"123456789001"` (12 dígitos, sem dígitos verificadores): inválido (R1). Um valor com o tamanho do CEI não é um CAEPF.
- Valor com mais de 256 caracteres: `isValid` false sem mais trabalho (C-NORM-8).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `123.456.789/001-00` | isValid | true | R1, R2, R4 a R6 | secondary | `dr-a8` (A8, `12345678900100`: dv1 = 8, dv2 = 8, 88 + 12 = 100 → 00) |
| `111.444.777/001-54` | isValid | true | R4 a R6 | secondary | `dr-a8` (A8, `11144477700154`: 42 + 12 = 54) |
| `280.012.389/002-36` | isValid | true | R4 a R6 | secondary | `dr-a8` (A8, `28001238900236`: 24 + 12 = 36) |
| `000.000.000/006-16` | isValid | true | R4 (r1 = 10, dv1 = 0) | derived | calculado de R4 a R6 |
| `000.000.000/018-42` | isValid | true | R5 (r2 = 10, dv2 = 0) | derived | calculado de R4 a R6 |
| `123.456.789/001-01` | isValid | false | R6 | derived | os dois últimos dígitos têm de ser `00` |
| `123.456.789/001-01` | format | `123.456.789/001-01` | R7 | derived | só máscara |
| `12345678900101` | parse | `12345678900101` | R8 | convention | C-NORM-6 |
| `123456789001` | isValid | false | R1 | convention | C-NORM-7 |
| `123456789001` | format | `invalid_input` | R1 | convention | C-NORM-7 |

Propriedades de ida e volta (C-SIG-3): para todo `x` em que `parse(x)` dá certo, `parse(format(x)) == parse(x)` e `isValid(format(x)) == isValid(x)`.

## Pontos em aberto

1. **Texto de Tier 1.** Nenhum texto da Receita que lemos informa o formato do número do CAEPF, os dois passos do dígito verificador nem o deslocamento `+ 12` (R4 a R6). Até lá, a função é `consensus` e não pode ser rotulada `official`. Bloqueia só o rótulo `official`, não o envio.
2. **O deslocamento `+ 12`.** O único apoio é `dr-a8`, que é ela mesma uma compilação. É a parte menos segura deste documento. Uma conferência com um número real de CAEPF resolveria.
3. **O ramo `r = 10`** (dv = 0) consta só em `dr-a8`. Os três exemplos verificados de `dr-a8` não passam por ele. Os dois exemplos derivados acima passam.
4. **Vínculo com o CPF.** Não se confere se o CAEPF tem de pertencer a uma base de CPF real. O vínculo é fato administrativo (IN RFB 1.828/2018 art. 10), não regra de número.
