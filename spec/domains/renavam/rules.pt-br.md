# RENAVAM (`renavam`)

> Proveniência: **consensus** · Status da fonte: **cited** · Família: `check-digit-documents` · Catálogo: `renavam.isValid`, `renavam.generate` · Status: ship (DEC-60)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

O código RENAVAM é o número de cadastro do veículo no sistema RENAVAM. A compilação secundária (`dr-a9`) diz que a Portaria DENATRAN 27/2013 o consolida como código de 11 dígitos: 10 dígitos de base e 1 dígito verificador. Códigos históricos antigos têm 9 dígitos. A Portaria dá o dígito verificador só como "peso 9". Os pesos e a regra do resto abaixo são de consenso (DEC-60).

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `portaria-denatran-27-2013` | Portaria DENATRAN 27/2013 (RENAVAM) | 1 | Artigo não capturado; "peso 9" (segundo `dr-a9`) | cited | Leitura parcial. Diz só "peso 9" para o dígito verificador. O tamanho de 11 dígitos e o preenchimento de 9 dígitos vêm da leitura da compilação (`dr-a9`). Não confirmado por nós |
| `dr-a9` | Compilação secundária de pesquisa (dez. 2026), seção A9 (RENAVAM) | 2 | seção A9 | read | Pesos, `r = (s × 10) mod 11`, o preenchimento de 9 dígitos, cinco exemplos (sem fonte rastreável; dois rotulados "vetor de ouro") |

O que as fontes **não** resolvem: o texto da Portaria para os pesos (diz só "peso 9"), qualquer máscara de exibição, e qualquer regra para o número zerado. Nenhuma fonte traz máscara. Nenhuma fonte rejeita o número zerado.

Citações erradas: nenhuma encontrada para o RENAVAM.

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `renavam.isValid` | predicate | `(value: string) -> bool` | nenhuma | nenhum (retorna `false`) |
| `renavam.generate` | generate | `(options?) -> string` | nenhuma (o catálogo não lista) | nenhum |

O catálogo não tem `renavam.format` nem `renavam.parse`.

## Normalização

- Valem C-NORM-1 a C-NORM-4, C-NORM-7 (por R3 e R4) e C-NORM-8.
- Separadores (C-NORM-3): só espaço ASCII. Nenhuma fonte traz máscara de exibição, então `.` e `-` são inválidos (Pontos em aberto).
- Alfabeto: só dígitos ASCII `0`-`9`.
- Tamanhos: 11 dígitos, ou 9 dígitos para código histórico completado por R3. Qualquer outro tamanho é inválido.
- Forma canônica: 11 dígitos, `63977791104`. Um valor de 9 dígitos é completado para 11 antes de qualquer conferência.
- Máscara de exibição: nenhuma nas fontes.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `renavam.R1` | A forma canônica tem 11 dígitos ASCII: 10 dígitos de base e 1 dígito verificador (posição 11) | isValid, generate | `portaria-denatran-27-2013` (11 dígitos, via `dr-a9`); C-NORM-6 | official | cited |
| `renavam.R2` | Separadores: só espaço ASCII. Qualquer outro caractere torna o valor inválido | todas | C-NORM-3 | convention | n/a |
| `renavam.R3` | Um valor de 9 dígitos é código histórico. Completa-se com dois zeros à esquerda até 11 dígitos (`00` + os 9 dígitos). Aplicam-se R5 a R7 ao valor completado. Não existe outro preenchimento | isValid | `portaria-denatran-27-2013` via `dr-a9` ("preenchidos com dois zeros à esquerda"); C-NORM-7 | official | cited |
| `renavam.R4` | Qualquer outro tamanho (10 dígitos, ou mais de 11) torna o valor inválido | isValid | C-NORM-7 | convention | n/a |
| `renavam.R5` | s = Σ dᵢ × wᵢ sobre os dígitos 1 a 10, com pesos w = 3, 2, 9, 8, 7, 6, 5, 4, 3, 2. O dígito 11 não entra na soma | isValid, generate | `dr-a9`; `portaria-denatran-27-2013` diz só "peso 9" | consensus | cited |
| `renavam.R6` | r = (s × 10) mod 11. DV = 0 se r = 10. Senão DV = r. O mapa completo está na tabela abaixo | isValid, generate | `dr-a9` | consensus | cited |
| `renavam.R7` | O dígito 11 deve ser igual ao DV de R6. Senão o valor é inválido | isValid | `dr-a9` | consensus | cited |
| `renavam.R8` | generate devolve um valor que cumpre R1 e R5 a R7. Os 10 dígitos de base são uniformes e aleatórios. Só para teste (C-SIG-5) | generate | C-SIG-5 | convention | n/a |

Mapa de restos de R6, completo. A linha m é s mod 11. A linha r é (s × 10) mod 11, que é igual a (11 − m) mod 11:

| m = s mod 11 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| r = (s × 10) mod 11 | 0 | 10 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 |
| DV | 0 | 0 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 |

Ou seja, DV = 11 − m, com 10 e 11 trocados por 0. O mapa é igual ao do PIS (`pis.R4`).

Exemplo calculado (`63977791104`):

- Dígitos 1 a 10: 6, 3, 9, 7, 7, 7, 9, 1, 1, 0. Produtos: 18, 6, 81, 56, 49, 42, 45, 4, 3, 0.
- s = 304. m = 304 mod 11 = 7. r = (3040) mod 11 = 4. DV = 4.
- O dígito 11 é 4: válido.

Exemplo com entrada de 9 dígitos (`123456789`, calculado):

- Completado: `00123456789`. Dígitos 1 a 10: 0, 0, 1, 2, 3, 4, 5, 6, 7, 8. s = 156. m = 2, r = 9, DV = 9.
- O dígito 11 é 9: válido.

## Casos de borda

- `""` e `"   "`: `isValid` falso (R4). Convenção.
- `"63977791104"`, `" 6397 7791 104 "`: os dois normalizam para `63977791104` e são válidos (R2). Convenção.
- `"6397-7791104"`, `"6397.7791104"`: `-` e `.` não são separadores de RENAVAM, então inválidos (R2). Convenção (Pontos em aberto).
- `"6397779110"` (10 dígitos): inválido (R4). Convenção.
- `"639777911"` (9 dígitos): completado para `00639777911`, DV 0, o dígito 11 é 1: inválido (R3, R7).
- `"123456789"` (9 dígitos): completado para `00123456789`, DV 9, válido (R3).
- `"00639884962"`: válido. Zeros à esquerda contam (C-NORM-1).
- Ramo `r = 0`: `"12345678900"` (s = 231, m = 0). Ramo `r = 10`: `"00000000060"` (s = 12, m = 1, r = 10 vira DV 0).
- Letras ou dígitos de largura total: inválido (R2, C-NORM-4).
- `"00000000000"`: passa em R5 a R7 e `isValid` devolve true. Nenhuma fonte o rejeita (Pontos em aberto).
- Strings de dígitos iguais `11111111111` a `99999999999`: só `00000000000` passa. Para d = 1 a 9, a string `ddddddddddd` tem DV = 6, 1, 7, 2, 8, 3, 9, 4, 0 (s = 49d), mas o dígito 11 é d, então falha em R7.
- Valor com mais de 256 caracteres: `isValid` false sem mais trabalho (C-NORM-8).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de caso | Fonte |
|---|---|---|---|---|---|
| `63977791104` | isValid | true | R1, R5-R7 | secondary | exemplo de `dr-a9` (s = 304, r = 4) |
| `72176426415` | isValid | true | R1, R5-R7 | secondary | exemplo de `dr-a9` (s = 204, r = 5) |
| `00639884962` | isValid | true | R5-R7 | secondary | exemplo de `dr-a9` (s = 284, r = 2) |
| `12345678900` | isValid | true | R6 (r = 0) | secondary | exemplo de `dr-a9` (s = 231) |
| `00012345679` | isValid | true | R6 (r = 9) | secondary | exemplo de `dr-a9` (s = 112, r = 9) |
| `00000000060` | isValid | true | R6 (r = 10, DV 0) | derived | s = 12, m = 1 |
| `123456789` | isValid | true | R3 (completado para `00123456789`) | derived | s = 156, r = 9 |
| `639777911` | isValid | false | R3, R7 | derived | completado `00639777911`, s = 275, DV 0, o dígito 11 é 1 |
| `6397779110` | isValid | false | R4 | convention | C-NORM-7 |
| `63977791105` | isValid | false | R7 | derived | DV deve ser 4 |
| `11111111111` | isValid | false | R7 | derived | DV seria 6 |
| `00000000000` | isValid | true | R5-R7 | derived | s = 0, DV 0; nenhuma regra o rejeita (Pontos em aberto) |
| nenhuma | generate | 11 dígitos, `isValid` true | R8 | model | propriedade (oráculo) |

Propriedade de ida e volta (C-SIG-3 não se aplica: não há `parse` nem `format`). Em todo sorteio, `isValid(generate()) == true`.

## Pontos em aberto

1. **Preenchimento (R3).** A regra de 9 dígitos vem da leitura que a compilação faz da Portaria 27/2013 (`dr-a9`: "devendo códigos históricos de 9 dígitos ser preenchidos com dois zeros à esquerda"). A Portaria é leitura parcial, e não lemos essa frase. `isValid` segue a compilação e aceita 9 dígitos depois de completados. Se o texto da Portaria disser outra coisa, R3 e as linhas de 9 dígitos mudam. Em aberto: o texto da Portaria confirma o preenchimento de 9 dígitos da R3?
2. **Pesos e resto.** A Portaria diz só "peso 9". Os pesos (R5) e a regra do resto (R6) são de consenso (`dr-a9`). O rótulo da função fica `consensus` até a Portaria ou outro texto Tier 1 trazer os pesos.
3. **Número zerado.** `00000000000` passa em R5 a R7. É a única string de dígitos iguais que passa. Nenhuma fonte o rejeita. A mesma questão vale para o PIS (DEC-62, `pis.R6`). Em aberto: rejeitar como convenção, ou aceitar como válido (comportamento atual)?
4. **Separadores.** Só espaço ASCII, por C-NORM-3, porque nenhuma fonte traz máscara. `-` e `.` são inválidos. Em aberto: manter assim, ou dizer quais separadores aceitar?
5. **Opções de `generate`.** O catálogo não lista nenhuma. Não há máscara nas fontes, então não se acrescenta `formatted` aqui. Em aberto: `renavam.generate` deve receber uma opção `formatted` quando houver uma máscara com fonte?
6. **Vetores sem fonte.** Os cinco exemplos do `dr-a9` não têm fonte rastreável. Dois têm o rótulo "vetor de ouro" sem fonte. Ficam só como `secondary`.
