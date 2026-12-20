# Moeda (`currency`)

> Proveniência: **consensus** · Status da fonte: **cited** · Família: `words-and-text` · Catálogo: `currency.format`, `currency.convertToWords`, `currency.parse` (sem doc de comportamento ainda) · Status: ship (DEC-60)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Os dois textos têm os mesmos ids de regra.

## O que é

Valor em reais como texto. Há duas formas: a exibição (`R$ 1.234,56`) e o valor por extenso (`mil duzentos e trinta e quatro reais e cinquenta e seis centavos`), usado em cheque e em texto de contrato. A Lei 9.069/1995 define o real e o centavo. Nenhum ato define o algoritmo por extenso. A gramática vem de fonte de consenso (Tier 2). A grafia da exibição vem do modelo de cheque da Resolução CMN 5.071/2023, citado por `dr-a18`.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `lei-9069-1995` | Lei 9.069/1995 | 1 | art. 1 §2 (centavo = 1/100 do real) | read | Define o real e o centavo. Não define palavras. O símbolo `R$` aparece só no texto de `dr-a18`, não na lei que lemos |
| `lei-7357-1985` | Lei 7.357/1985 (Lei do Cheque) | 1 | art. 12 | cited | Citado em `dr-a18`. Texto: "Feita a indicação da quantia em algarismos e por extenso, prevalece esta no caso de divergência." Não define gramática |
| `res-cmn-5071-2023` | Resolução CMN 5.071, de 26/04/2023 | 1 | modelo-padrão do cheque e CCF (via `dr-a18`) | cited | Exemplos: `R$ 100,00 (cem reais)` e `R$ 3,41 (três reais e quarenta e um centavos)`. Não lido por nós |
| `dr-a18` | Compilação secundária de pesquisa (dez. 2026), seção A18 (valores por extenso) | 2 | Seção A18 | read | Fonte das regras de gramática (ABL, Tier 2) e das citações acima. Não cita livro nem página da gramática |
| - | Decreto 12.002/2024 | 1 | via `dr-a18` | cited | Manda grafar o valor em algarismos com o extenso entre parênteses, em atos federais. Não muda o algoritmo desta função |

O que as fontes **não** resolvem: nenhuma diz o algoritmo por extenso, nem a forma do singular, nem o tratamento de zero, negativo ou limite. Essas partes são convenção ou ponto em aberto.

Citações erradas: nenhuma para esta função. Não use Lei 9.069/1995 como fonte de regra de palavras. Ela só define o real e o centavo.

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `currency.format` | format | `(value: string, options?) -> string` | nenhuma | `invalid_input` |
| `currency.convertToWords` | convert | `(value: string, options?) -> string` | `fourteen: "quatorze" \| "catorze" = "quatorze"` (nome proposto, ponto em aberto 7) | `invalid_input`, `out_of_range` (limite a definir, ponto em aberto 2), `invalid_argument` (opção com valor errado) |
| `currency.parse` | parse | `(value: string) -> string` | nenhuma | não especificada (sem doc de comportamento ainda) |

## Normalização

- **Entrada é texto**, nunca número de ponto flutuante (regra R1).
- Vale C-NORM-2 (trim, inclui U+00A0) e C-NORM-4 (só dígitos ASCII `0`-`9`).
- Sem separador de entrada. O ponto `.` é o separador decimal. Vírgula e ponto de milhar não são aceitos na entrada (R1, R2).
- Forma de exibição: `R$ ` + inteiro com `.` a cada três dígitos + `,` + sempre dois dígitos (R3, R4).
- Forma por extenso: minúsculas, sem zeros à esquerda, sem maiúscula inicial.

## Regras

| Id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `currency.R1` | A entrada é string decimal: dígitos ASCII, um ponto opcional e uma ou duas casas depois dele (`1234`, `1234.5`, `1234.56`). Vírgula decimal, ponto de milhar e outros caracteres são inválidos | format, convertToWords | C-NORM-2, C-NORM-4; tipo de entrada: ponto em aberto 1 | convention | - |
| `currency.R2` | Entrada vazia, de forma errada ou com mais de duas casas levanta `invalid_input`. Nada é arredondado | format, convertToWords | C-ERR-1 (`invalid_input`); ponto em aberto 10 | convention | - |
| `currency.R3` | `format` escreve `R$ ` seguido do valor com vírgula decimal e dois dígitos: `100` vira `R$ 100,00`; `3.41` vira `R$ 3,41` | format | `res-cmn-5071-2023` (exemplos), via `dr-a18` | consensus | cited |
| `currency.R4` | Milhar com `.` a cada três dígitos (`1.234,56`). Um espaço (U+0020) entre `R$` e o número | format | Convenção. O exemplo de `dr-a18` não mostra milhar. Ponto em aberto 5 | convention | - |
| `currency.R5` | Um real tem 100 centavos. O centavo é a centésima parte do real | convertToWords | `lei-9069-1995` art. 1 §2 | official | read |
| `currency.R6` | `convertToWords` escreve a parte inteira por extenso, seguida de "real" (valor 1) ou "reais" (demais valores). Se houver centavos, junta "e" e o número por extenso com "centavo" (1) ou "centavos" (demais) | convertToWords | `res-cmn-5071-2023` (exemplo "três reais e quarenta e um centavos"); `lei-7357-1985` art. 12 | consensus | cited |
| `currency.R7` | Sem centavos, não há parte de centavos: `100` vira "cem reais" | convertToWords | `res-cmn-5071-2023` (exemplo "R$ 100,00 (cem reais)") | consensus | cited |
| `currency.R8` | Singular: "um real" e "um centavo". `dr-a18` não diz a forma do singular | convertToWords | Nenhuma fonte lida. Ponto em aberto 3 | convention | unconfirmed |
| `currency.R9` | "cem" para exatamente 100 dentro do grupo. "cento" antes de dezena ou unidade ("cento e um") | convertToWords | `dr-a18` (gramática, ABL, Tier 2) | consensus | cited |
| `currency.R10` | Não se escreve "um" antes de "mil" ("mil e quinhentos reais") | convertToWords | `dr-a18` | consensus | cited |
| `currency.R11` | "e" dentro de cada grupo de três dígitos ("duzentos e trinta"). Entre grupos, "e" só antes do último grupo, quando ele vale menos de 100 ou é centena redonda ("mil e duzentos"). Caso contrário, sem "e" ("mil duzentos e trinta") | convertToWords | `dr-a18` | consensus | cited |
| `currency.R12` | "de" depois de escala exata (milhão, bilhão) quando nada vem depois: "um milhão de reais". Com algo depois, não: "um milhão e quinhentos mil reais" | convertToWords | `dr-a18` | consensus | cited |
| `currency.R13` | "quatorze" é a grafia padrão. Com `fourteen: "catorze"`, a grafia é "catorze" | convertToWords | `dr-a18` ("quatorze como padrão, oferecendo 'catorze' como opção configurável") | consensus | cited |

Conta de regras: R1 a R13. Flexão feminina não é regra desta função (ponto em aberto 6).

## Casos de borda

- `""` e `"   "`: `invalid_input` (R2). Convenção.
- `"1234,56"` e `"1.234,56"`: `invalid_input` (R1). Convenção. Ponto em aberto 1.
- `"1234.5"`: vale como `1234.50` (R1). Convenção.
- `"1234.567"`: `invalid_input` (R2). Convenção, sem arredondamento.
- `"-12.30"`: sem regra. Ponto em aberto 4.
- `"١٢٣.٠٠"` (dígitos árabe-índicos): `invalid_input` (C-NORM-4).
- `"0"` e `"0.00"`: sem regra. Ponto em aberto 4.
- `"0.01"`: "um centavo" (R6, R8). O singular não tem fonte.
- `"0.50"`: "cinquenta centavos", sem parte de reais. Convenção: nenhuma fonte diz esta forma.
- `"100"`: "cem reais" (R7, R9).
- `"101"`: "cento e um reais" (R9).
- `"1000"`: "mil reais" (R10).
- `"1000000"`: "um milhão de reais" (R12).
- `"1500000"`: "um milhão e quinhentos mil reais" (R11, R12).
- `"1000230"`: "um milhão duzentos e trinta reais" (R11).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de caso | Fonte |
|---|---|---|---|---|---|
| `100` | format | `R$ 100,00` | R3 | secondary | `dr-a18` (modelo de cheque) |
| `3.41` | format | `R$ 3,41` | R3 | secondary | `dr-a18` (modelo de cheque) |
| `1234.56` | format | `R$ 1.234,56` | R3, R4 | derived | Máscara. O milhar é convenção (R4). Conferido com script |
| `100` | convertToWords | `cem reais` | R6, R7, R9 | secondary | `dr-a18` ("R$ 100,00 (cem reais)") |
| `3.41` | convertToWords | `três reais e quarenta e um centavos` | R6 | secondary | `dr-a18` (modelo de cheque) |
| `101` | convertToWords | `cento e um reais` | R9 | derived | Regra R9. Conferido com script |
| `1500` | convertToWords | `mil e quinhentos reais` | R10, R11 | secondary | `dr-a18` ("mil e quinhentos") |
| `1200` | convertToWords | `mil e duzentos reais` | R11 | secondary | `dr-a18` ("mil e duzentos") |
| `1230` | convertToWords | `mil duzentos e trinta reais` | R11 | secondary | `dr-a18` ("mil duzentos e trinta") |
| `1000000` | convertToWords | `um milhão de reais` | R12 | secondary | `dr-a18` ("um milhão de reais") |
| `1500000` | convertToWords | `um milhão e quinhentos mil reais` | R11, R12 | secondary | `dr-a18` ("um milhão e quinhentos mil reais") |
| `1000230` | convertToWords | `um milhão duzentos e trinta reais` | R11 | derived | Regra R11. Conferido com script |
| `1234.56` | convertToWords | `mil duzentos e trinta e quatro reais e cinquenta e seis centavos` | R6, R11 | derived | Conferido com script |
| `0.50` | convertToWords | `cinquenta centavos` | R6 | convention | Sem parte de reais. Nenhuma fonte diz esta forma |
| `0.01` | convertToWords | `um centavo` | R6, R8 | convention | Singular sem fonte (R8) |

Os casos `secondary` vêm da compilação secundária (`dr-a18`), que é Tier 2. O texto de origem (Resolução CMN 5.071) não foi lido. Os casos `derived` foram calculados pelo script de conferência, que segue as regras acima. Nenhum deles é `official`.

## Pontos em aberto
1. **Tipo de entrada.** O texto usa string decimal (`"1234.56"`). A alternativa é centavos inteiros (`123456`). A string decimal evita ponto flutuante e mantém a forma legível. Nenhuma fonte decide. Em aberto: manter a string decimal ou usar centavos inteiros? Se mudar, R1 e os exemplos mudam.
2. **Valor máximo (`out_of_range`).** Nenhuma fonte fixa limite. C-ERR-1 usa `10**18` como exemplo, mas é um exemplo de `number.convertToWords`, não limite desta função. Em aberto: qual é o limite?
3. **Singular (R8).** "um real" e "um centavo" não têm fonte lida. Em aberto: qual gramática citável dá o singular? Antes de subir a proveniência, precisa dela.
4. **Negativo e zero.** Sem fonte. Proposta: `format` de `-12.30` vira `-R$ 12,30`. `convertToWords` recusa sinal com `invalid_input`. Zero: "zero reais" ou erro. Em aberto: decidir a regra de sinal e de zero.
5. **Milhar e espaço (R4).** O exemplo de `dr-a18` mostra `R$ 100,00` e não mostra milhar. O ponto de milhar e o espaço comum são convenção. Alternativa: espaço sem quebra (U+00A0), para a linha não quebrar entre `R$` e o número. Em aberto: qual espaço usar?
6. **Flexão feminina.** `dr-a18` cita a flexão feminina como regra geral ("duas mil, duzentas"). Para moeda ela não muda nada: reais e centavos são masculinos. Por isso não entra como opção de `currency`. A regra fica com `number.convertToWords`, que ainda não tem doc. Em aberto: confirmar que a flexão fica fora de `currency`.
7. **Opção catorze.** A fonte existe (`dr-a18`). O nome da opção (`fourteen`) é proposta. Em aberto: confirmar o nome da opção.
8. **Fonte da gramática.** `dr-a18` cita "ABL / Gramática normativa" sem título nem página. R9 a R13 ficam `consensus` com status `cited` até haver citação exata.
9. **Textos não lidos.** Só a Lei 9.069 art. 1 §2 foi conferida no texto. Lei 7.357 art. 12, Resolução CMN 5.071/2023 e Decreto 12.002/2024 vêm só de `dr-a18`. O símbolo `R$` também.
10. **Casas decimais acima de duas (R2).** Proposta: `invalid_input`, sem arredondamento. Em aberto: confirmar esta regra?
11. **`currency.parse`.** Ainda não tem doc de comportamento. Em aberto: a forma canônica de saída dele deve ser decidida junto com o ponto 1?
