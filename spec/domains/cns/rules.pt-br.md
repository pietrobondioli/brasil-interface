# Cartão Nacional de Saúde (`cns`)

> Catálogo (gerado, não editar): família `check-digit-documents` · `cns.format` (consensus, cited, ainda sem contrato), `cns.isValid` (consensus, cited, ainda sem contrato), `cns.parse` (consensus, cited, ainda sem contrato)

> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O CNS (Cartão Nacional de Saúde, também chamado Cartão SUS) é o número único de identificação dos usuários do SUS. O Ministério da Saúde gera o número e ele vale em todo o território nacional (Portaria GM/MS 940/2011, art. 2 e art. 15). O número tem 15 dígitos e dois tipos. O **definitivo** começa com 1 ou 2 e tem dígito verificador. O **provisório** começa com 7, 8 ou 9 e foi emitido sem vínculo com o PIS. A portaria não traz o algoritmo do dígito verificador. Por isso as regras deste documento são de consenso (Tier 2).

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `portaria-gm-ms-940-2011` | Portaria GM/MS 940, de 28/04/2011 (Sistema Cartão Nacional de Saúde) | 1 | art. 2, 8 e 15; Anexo (especificações do cartão) | read | Lida no texto arquivado. Diz que o número é único e gerado pelo Ministério da Saúde. Não diz o tamanho (15 dígitos) nem o algoritmo do dígito verificador |
| `dr-a7` | Compilação secundária de pesquisa (dez. 2026), seção A7 (CNS) | 2 | Seção A7 | cited | Traz os dois tipos, as fórmulas e seis exemplos. Cita a portaria, mas o texto da portaria não reproduz o algoritmo. Conferida por consistência interna, não como autoridade |

O que as fontes **não** resolvem: o tamanho de 15 dígitos, a fórmula do tipo definitivo e a do provisório vêm só de `dr-a7`. Nenhum texto de Tier 1 lido confirma essas regras. Por isso a proveniência é `consensus` e o status é `cited`. O rótulo `official` espera um texto do Ministério da Saúde que traga o algoritmo.

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `cns.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |
| `cns.format` | format | `(value: string) -> string` | nenhuma | `invalid_input` |
| `cns.parse` | parse | `(value: string) -> string` | nenhuma | `invalid_input` |

## Normalização

- Valem C-NORM-1, C-NORM-2, C-NORM-4 e C-NORM-7. C-NORM-5 não se aplica (só dígitos).
- Separadores (C-NORM-3): só o espaço ASCII, em qualquer posição. As fontes não definem máscara com outros separadores. Ponto, hífen e barra são caracteres inválidos.
- Alfabeto: somente dígitos ASCII `0`-`9`.
- Tamanho: exatamente 15 depois da normalização. Sem preenchimento.
- Forma canônica: 15 dígitos, `123456789010000`.
- Máscara de exibição: nenhuma nas fontes (DEC-105). `format` devolve a forma canônica.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `cns.R1` | Depois da normalização, o valor tem 15 dígitos ASCII | all | `dr-a7` (A7, "15 dígitos"); C-NORM-7 | consensus | cited |
| `cns.R2` | Só o espaço ASCII é separador. Qualquer outro caractere torna o valor inválido | all | C-NORM-3, C-NORM-4 | convention | n/a |
| `cns.R3` | O primeiro dígito define o tipo: 1 ou 2 é definitivo (R4 a R6); 7, 8 ou 9 é provisório (R7). Outro primeiro dígito não tem tipo nas fontes: `isValid` devolve `false` até a decisão DEC-104 | isValid | `dr-a7` (A7, tipos) | consensus | cited |
| `cns.R4` | Definitivo, passo 1: s = soma de d(p) × (16 − p) para p = 1 a 11, com d(p) o dígito na posição p (pesos 15 a 5). r = s mod 11. Se r = 0, dv = 0. Se r = 2 a 10, dv = 11 − r. Se r = 1, vale R5 | isValid | `dr-a7` (A7, definitivo) | consensus | cited |
| `cns.R5` | Definitivo, caso r = 1 (dv seria 10): s2 = s + 2. As posições 12 a 14 são `001` e a posição 15 é dv2 = 11 − (s2 mod 11). Como s ≡ 1 (mod 11), s2 mod 11 = 3, então dv2 = 8 sempre. O número fica pis11 + `001` + `8` | isValid | `dr-a7` (A7, caso dv = 10); cálculo derivado | consensus | cited |
| `cns.R6` | Definitivo, demais casos (r = 0 ou r = 2 a 10): as posições 12 a 14 são `000` e a posição 15 é o dv de R4 | isValid | `dr-a7` (A7, definitivo) | consensus | cited |
| `cns.R7` | Provisório (primeiro dígito 7, 8 ou 9): válido quando a soma de d(p) × (16 − p) para p = 1 a 15 é divisível por 11. Não há dígito verificador separado | isValid | `dr-a7` (A7, provisório) | consensus | cited |
| `cns.R8` | `format` devolve os 15 dígitos canônicos quando R1 e R2 valem. Não confere R3 a R7 (C-SIG-2) | format | C-SIG-2; DEC-105 | convention | n/a |
| `cns.R9` | `parse` devolve a forma canônica quando R1 e R2 valem. Não confere R3 a R7 (C-SIG-2) | parse | C-NORM-6, C-SIG-2 | convention | n/a |

Tabela de restos para R4 (pis11 é a parte definitiva sem o dígito):

| r = s mod 11 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| dv | 0 | R5 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 |

Exemplos trabalhados (de `dr-a7`, conferidos aqui):

- R4, plain (`123456789010000`): pis11 = `12345678901`. s = 1·15 + 2·14 + 3·13 + 4·12 + 5·11 + 6·10 + 7·9 + 8·8 + 9·7 + 0·6 + 1·5 = 440. r = 0, dv = 0. Resultado: `12345678901` + `000` + `0`.
- R4, plain (`200055910360003`): pis11 = `20005591036`. s = 272. r = 8, dv = 3.
- R5 (`100000000060018`): pis11 = `10000000006`. s = 45. r = 1, então s2 = 47, 47 mod 11 = 3, dv2 = 8. Resultado: `10000000006` + `001` + `8`. Conferência: a soma com pesos 15 a 1 dos 15 dígitos é 45 + 2 + 8 = 55, divisível por 11.
- R7 (`700000000000005`): soma com pesos 15 a 1 = 7·15 + 5·1 = 110, divisível por 11.
- R7 (`898001161218361`): soma = 495, divisível por 11.
- R7 (`900012345678906`): soma = 396, divisível por 11.

## Casos de borda

- `""` e `"   "`: `isValid` false; `format` e `parse` dão `invalid_input` (R1). Convenção.
- `"123 456 789 010 000"`: válido. O espaço é separador (R2). Igual a `123456789010000`.
- `"123.456.789-010000"`: inválido. Ponto e hífen não são separadores de CNS (R2). Convenção, C-NORM-3.
- `"12345678901000"` (14 dígitos) e `"1234567890100000"` (16 dígitos): inválidos (R1). Sem preenchimento, sem corte.
- `"１２３４５６７８９０１００００"` (dígitos de largura cheia): inválido (C-NORM-4).
- `"123456789010001"`: dv errado (deveria ser 0). `isValid` false (R6). `format` ainda devolve `123456789010001` (R8).
- `"100000000060010"`: caso r = 1, mas as posições 12 a 15 deveriam ser `0018`. `isValid` false (R5).
- `"111111111111111"`: pis11 = `11111111111` tem r = 0, então o dv é 0 e o número certo é `111111111110000`. `isValid` false (R6).
- `"700000000000006"`: soma com pesos 15 a 1 = 7·15 + 6·1 = 111, resto 1 na divisão por 11. `isValid` false (R7).
- `"000000000000000"`: primeiro dígito 0. Nenhum tipo nas fontes: `isValid` false pela recomendação de DEC-104, mesmo que a soma fosse divisível por 11.
- Valor com mais de 256 caracteres: `isValid` false sem mais trabalho (C-NORM-8).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `123456789010000` | isValid | true | R1, R2, R4, R6 | secondary | `dr-a7` (A7, plain, dv = 0) |
| `200055910360003` | isValid | true | R4, R6 | secondary | `dr-a7` (A7, s = 272, dv = 3) |
| `100000000060018` | isValid | true | R3, R5 | secondary | `dr-a7` (A7, caso dv = 10) |
| `700000000000005` | isValid | true | R7 | secondary | `dr-a7` (A7, provisório) |
| `898001161218361` | isValid | true | R7 | secondary | `dr-a7` (A7, provisório) |
| `900012345678906` | isValid | true | R7 | secondary | `dr-a7` (A7, provisório) |
| `123456789010001` | isValid | false | R6 | derived | dv deveria ser 0 |
| `100000000060010` | isValid | false | R5 | derived | posições 12 a 15 deveriam ser `0018` |
| `123456789010001` | format | `123456789010001` | R8 | derived | só forma, sem conferir dv |
| `1234567890100` | parse | `invalid_input` | R1 | convention | C-NORM-7 |
| `123 456 789 010 000` | parse | `123456789010000` | R2, R9 | convention | C-NORM-3 |

Propriedades de ida e volta (C-SIG-3): para todo `x` em que `parse(x)` dá certo, `parse(format(x)) == parse(x)` e `isValid(format(x)) == isValid(x)`.

## Pontos em aberto

1. **Texto de Tier 1.** Nenhum texto do Ministério da Saúde lido traz o algoritmo, o tamanho de 15 dígitos ou os dois tipos. Até lá a função é `consensus` e não pode ser rotulada `official`. Próximo passo: achar e arquivar uma nota técnica do DATASUS ou da Portaria de Consolidação que traga o algoritmo.
2. **Primeiro dígito fora de 1, 2, 7, 8 e 9** (DEC-104). Nenhuma fonte define o tipo deles. A recomendação é `isValid` false.
3. **Máscara de exibição** (DEC-105). Os cartões mostram o número com espaços, mas nenhuma fonte lida define a máscara. Por enquanto `format` devolve os 15 dígitos.
4. **Vínculo com o PIS** no tipo definitivo. A fonte diz que o número deriva do PIS/PASEP, mas não diz como. `isValid` não confere se as 11 primeiras posições são um PIS válido. O algoritmo do PIS fica no domínio `pis`.
5. **Exemplos de `dr-a7`.** A própria compilação diz que a maioria dos vetores de teste não tem documento rastreável. Os exemplos acima foram recalculados aqui. Só os seis casos conferidos entram como `secondary`.
