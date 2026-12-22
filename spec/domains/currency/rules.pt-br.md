# Moeda (`currency`)

> Catálogo (gerado, não editar): família `words-and-text` · `currency.convertToWords` (consensus, cited), `currency.format` (consensus, cited), `currency.parse` (consensus, cited, ainda sem contrato)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Os dois textos têm os mesmos ids de regra.

## O que é

Valor em reais como texto. Há duas formas: a exibição (`R$ 1.234,56`) e o valor por extenso (`mil duzentos e trinta e quatro reais e cinquenta e seis centavos`), usado em cheque e em texto de contrato. A Lei 9.069/1995 define o real e o centavo. Nenhum ato define o algoritmo por extenso: os atos citados mostram a forma por exemplo, mas não a enunciam. A gramática vem de fonte de consenso (Tier 2). A grafia da exibição vem do modelo de cheque da Resolução CMN 5.071/2023, citado por `dr-a18`.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `lei-9069-1995` | Lei 9.069/1995 | 1 | art. 1º, § 2º (centavo); art. 25, § 2º ("R$ 0,01 (um centavo de REAL)"); art. 1º, § 5º (frações) | read | Define o real e o centavo. Não define palavras. A forma "de REAL" do art. 25, § 2º não é copiada (ponto em aberto 3). O símbolo `R$` aparece no art. 1º, § 1º |
| `lei-7357-1985` | Lei 7.357/1985 (Lei do Cheque) | 1 | art. 12 | read | Texto: "Feita a indicação da quantia em algarismos e por extenso, prevalece esta no caso de divergência." Só diz qual forma prevalece em divergência. Não define gramática |
| `res-cmn-5071-2023` | Resolução CMN 5.071, de 26/04/2023 | 1 | art. 2º, V; art. 3º; art. 6º, caput ("R$100,00 (cem reais)"); art. 10, § 1º, I ("R$3,41 (três reais e quarenta e um centavos)"); art. 18, caput ("R$6,82 (seis reais e oitenta e dois centavos)") | read | Lida no texto de `res-cmn-5071-2023.json`. Só exemplos impressos e o modelo do cheque: não enuncia a gramática. Art. 3º: ver ponto em aberto 13 |
| `lc-214-2025` | Lei Complementar 214/2025 | 1 | arts. 82, alínea a; 164; 259; 484; 517, inciso V; 537, § 4º (exemplos impressos) | read | Só os exemplos impressos conferidos. Não enuncia a gramática |
| `lei-15321-2025` | Lei 15.321/2025 | 1 | art. 2º, § 1º; art. 3º; art. 12 (exemplos impressos) | read | Só exemplos impressos. Põe vírgula entre classes (ponto em aberto 12) |
| `decreto-12002-2024` | Decreto 12.002/2024 | 1 | art. 11, lista de grafia de números, item 2.3 | read | Em atos federais, valor monetário vai em algarismos seguido do extenso entre parênteses. Não muda o algoritmo desta função |
| `febraban-fb-0061-2021` | Convenção da Cobrança FEBRABAN FB-0061/2021 | 2 | art. 21, item II ("R$ 2.000,00 (dois mil reais)") | read | Tier 2. Só exemplo impresso, usado como `secondary` |
| `dr-a18` | Compilação secundária de pesquisa, seção A18 | 2 | Seção A18 | read | Fonte das regras de gramática (ABL, Tier 2) e dos exemplos `secondary`. Não cita livro nem página. Cita a flexão feminina em geral (R18) |

O que as fontes **não** resolvem: nenhuma enuncia o algoritmo por extenso, a forma do singular "um real", zero, valor negativo, nem limite máximo. Essas partes são convenção ou decisão pendente.

Citações erradas: nenhuma para esta função. Não use Lei 9.069/1995 como fonte de regra de palavras. Ela só define o real e o centavo.

## Funções

| Id | Tipo | Assinatura (canônica) | Opções | Erros |
|---|---|---|---|---|
| `currency.format` | format | `(value: string) -> string` | nenhuma | `invalid_input` |
| `currency.convertToWords` | convert | `(value: decimal, options?) -> string` | `fourteen: "quatorze" \| "catorze" = "quatorze"` (R13) | `invalid_input` (R1, R2, R19), `out_of_range` (R16), `invalid_argument` (opção com valor errado ou chave desconhecida, C-OPT-1, C-OPT-2) |
| `currency.parse` | parse | `(value: string) -> string` | nenhuma | `invalid_input` (R20, R23) |

`decimal` é a string decimal de contract-format §5 (`"1234.56"`). Não é número de ponto flutuante.

## Normalização

- **Entrada é texto**, nunca número de ponto flutuante (regra R1).
- Vale C-NORM-2 (trim, inclui U+00A0) e C-NORM-4 (só dígitos ASCII `0`-`9`).
- Sem separador de entrada. O ponto `.` é o separador decimal. Vírgula e ponto de milhar não são aceitos na entrada (R1, R2).
- Em `convertToWords`, a ordem é: opções, limite de 256 caracteres (C-NORM-8), trim, forma (R1, R19), limite de valor (R16). Em `format` é a mesma, sem opções e sem limite de valor.
- Forma de exibição: `R$ ` + inteiro com `.` a cada três dígitos + `,` + sempre dois dígitos (R3, R4).
- Forma por extenso: minúsculas, sem zeros à esquerda, sem maiúscula inicial, uma palavra separada por um espaço, sem vírgula (R17).

## Regras

| Rule id | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `currency.R1` | A entrada é string decimal: dígitos ASCII, um ponto opcional e uma ou duas casas depois dele (`1234`, `1234.5`, `1234.56`). Vírgula decimal, ponto de milhar e outros caracteres são inválidos | format, convertToWords | C-NORM-2, C-NORM-4; tipo `decimal` (contract-format §5) | convention | - |
| `currency.R2` | Entrada vazia, de forma errada ou com mais de duas casas levanta `invalid_input`. Nada é arredondado | format, convertToWords | C-ERR-1 (`invalid_input`); ponto em aberto 10 | convention | - |
| `currency.R3` | `format` escreve `R$ ` seguido do valor com vírgula decimal e dois dígitos: `100` vira `R$ 100,00`; `3.41` vira `R$ 3,41` | format, parse | `lc-214-2025` art. 537, § 4 (impresso `R$ 34,33` e `R$ 157,87`, com espaço depois de `R$`), via `dr-a18` | consensus | cited |
| `currency.R4` | Milhar com `.` a cada três dígitos (`1.234,56`). Um espaço (U+0020) entre `R$` e o número | format | Convenção. Ponto de milhar impresso em `lc-214-2025` ("R$ 1.000.000,00"); tipo do espaço: ponto em aberto 5 | convention | - |
| `currency.R5` | Um real tem 100 centavos. O centavo é a centésima parte do real | convertToWords | `lei-9069-1995` art. 1º, § 2º | official | read |
| `currency.R6` | `convertToWords` escreve a parte inteira por extenso, seguida de "real" (valor inteiro 1) ou "reais" (demais valores). Se houver centavos (1 a 99), junta " e " e o número por extenso com "centavo" (1) ou "centavos" (demais). Sem parte inteira, só os centavos: "cinquenta centavos" | convertToWords | `res-cmn-5071-2023` art. 10, § 1º, I e art. 18, caput (exemplos impressos); `lc-214-2025` art. 537, § 4º; `lei-7357-1985` art. 12 (só precedência, não forma) | consensus | cited |
| `currency.R7` | Sem centavos, não há parte de centavos: `100` vira "cem reais" | convertToWords | `res-cmn-5071-2023` art. 6º, caput ("R$100,00 (cem reais)") | consensus | cited |
| `currency.R8` | Singular: "um real" (valor inteiro 1) e "um centavo" (1 centavo). "um centavo" é impresso em `lei-9069-1995` art. 25, § 2º, com "de REAL", que não copiamos (ponto em aberto 3). Não há fonte lida para "um real" | convertToWords | `lei-9069-1995` art. 25, § 2º (só "um centavo"); "um real": nenhuma | convention | unconfirmed |
| `currency.R9` | "cem" para exatamente 100 dentro da classe ("cem reais", "cem mil reais"). "cento" antes de dezena ou unidade ("cento e um", "cento e cinquenta e sete") | convertToWords | `res-cmn-5071-2023` art. 6º; `lc-214-2025` art. 259 ("cem mil reais") e art. 537, § 4º ("cento e cinquenta e sete reais"); `dr-a18` (gramática ABL, Tier 2) | consensus | cited |
| `currency.R10` | Não se escreve "um" antes de "mil" ("mil reais", "mil e quinhentos reais"). "um" fica antes de "milhão" e "bilhão" ("um milhão de reais") | convertToWords | `dr-a18` (gramática ABL, Tier 2) | consensus | cited |
| `currency.R11` | Dentro de cada classe (unidades, mil, milhão, bilhão), "e" entre centenas, dezenas e unidades ("duzentos e trinta"). Entre classes, "e" só antes da última classe não zero, e só quando ela vale menos de 100 ou é centena redonda (100, 200, … 900). Caso contrário, espaço ("mil e duzentos", "mil duzentos e trinta", "mil e um", "mil e cem", "dois milhões e cem") | convertToWords | `dr-a18` (gramática ABL, Tier 2); `lc-214-2025` art. 164 ("três milhões e seiscentos mil reais") e art. 484 ("três bilhões e oitocentos milhões de reais"); `lei-15321-2025` art. 2º, § 1º ("duzentos e sete mil e trinta e sete reais") | consensus | cited |
| `currency.R12` | "de" depois de escala exata: se a parte inteira termina em "milhão"/"milhões" ou "bilhão"/"bilhões" (nenhuma classe menor depois), põe-se "de" antes de "reais" ("um milhão de reais"). Com centavos, o "de" fica ("um milhão de reais e cinquenta centavos"). Com classe menor depois, não há "de" ("um milhão e quinhentos mil reais") | convertToWords | `dr-a18` (gramática ABL, Tier 2); `lei-15321-2025` art. 12 ("dez milhões de reais") e art. 3º ("cinco bilhões de reais"); `lc-214-2025` art. 82, alínea a ("um milhão de reais") | consensus | cited |
| `currency.R13` | "quatorze" é a grafia padrão, para 14 em qualquer classe ("quatorze reais", "cento e quatorze reais", "mil e quatorze reais", "quatorze centavos"). Com `fourteen: "catorze"`, a grafia é "catorze" nos mesmos lugares | convertToWords | `dr-a18` ("quatorze como padrão, oferecendo 'catorze' como opção configurável") | consensus | cited |
| `currency.R14` | Valor negativo não é aceito: `-` não faz parte da forma (R1). `-12.30` levanta `invalid_input` | convertToWords | Convenção. Decisão pendente DEC-87 (ponto em aberto 4) | convention | - |
| `currency.R15` | Zero (`0`, `0.00`) vira "zero reais" | convertToWords | Convenção. Nenhuma fonte trata zero. Decisão pendente DEC-87 (ponto em aberto 4) | convention | - |
| `currency.R16` | A parte inteira vai até 999 bilhões, 999 milhões, 999 mil e 999 reais (menos de 1.000.000.000.000). Parte inteira igual ou acima disso levanta `out_of_range`. Os centavos não contam para o limite. Não há escala "trilhão" | convertToWords | Convenção. Nenhuma fonte fixa limite. Decisão pendente DEC-87 (ponto em aberto 2) | convention | - |
| `currency.R17` | Forma: tudo em minúsculas; palavras separadas por um espaço (U+0020); sem vírgula, sem hífen, sem espaço no começo ou no fim. A forma segue o cheque (`res-cmn-5071-2023` art. 10, § 1º, I), sem a vírgula que `lei-15321-2025` art. 2º, § 1º põe entre classes (ponto em aberto 12) | convertToWords | Convenção, com referência ao modelo de cheque | convention | - |
| `currency.R18` | Não há flexão feminina em valor monetário: "real" e "centavo" são masculinos, e o numeral que conta reais fica no masculino ("dois mil reais", "duzentos mil reais"). Formas femininas ("duas mil", "duzentas") ficam com `number.convertToWords`, pendente (ponto em aberto 6) | convertToWords | Convenção. `dr-a18` cita a flexão feminina em geral, não para moeda | convention | - |
| `currency.R19` | A parte inteira precisa de pelo menos um dígito: `.50` é inválido e `0.50` é válido. Zeros à esquerda não mudam o valor: `0100.00` é `100.00` | format, convertToWords | C-NORM-2, C-NORM-4; convenção | convention | - |
| `currency.R20` | `parse` aceita a forma que `format` escreve (R3, R4): um `R$` opcional seguido de um espaço (U+0020), depois a parte inteira, depois vírgula decimal e exatamente dois dígitos. `R$ 1.234,56`, `1.234,56`, `1234,56` e `0,50` são válidos. Qualquer outro texto levanta `invalid_input` | parse | R3, R4; `lc-214-2025` art. 259 (forma impressa "R$ 100.000,00", com espaço depois de `R$`); DEC-138 (`R$` opcional e vírgula sem pontos) | convention | - |
| `currency.R21` | Pontos de milhar, quando existem, agrupam os dígitos de três em três (`1.234`, `12.345.678`). `1.23,45`, `1234.5,00` e `1.2345,00` são inválidos. Zeros à esquerda na parte inteira são aceitos (`0.100,00` é `100.00`) | parse | R4; DEC-138 | convention | - |
| `currency.R22` | `parse` devolve string decimal com duas casas e ponto, sem separador de milhar e sem zero à esquerda além de um `0` antes do ponto: `1234.56`, `0.50`, `100.00`. Um real são 100 centavos (R5) | parse | R5 (`lei-9069-1995` art. 1 §2); DEC-138 | convention | - |
| `currency.R23` | `parse` nunca arredonda e nunca confere limite: os dígitos que lê são os dígitos que devolve. Não aceita sinal: `-R$ 1,00` é inválido. Valor com mais de 256 caracteres levanta `invalid_input` (C-NORM-8) | parse | C-NORM-8; DEC-138 | convention | - |

### Algoritmo de `convertToWords`

Os passos valem na ordem. Cada passo cita a regra que ele aplica.

1. **Opções.** `fourteen` é `quatorze` ou `catorze` (padrão `quatorze`). Outro valor, ou outra chave, levanta `invalid_argument` (R13, C-OPT-1, C-OPT-2).
2. **Tamanho.** Mais de 256 caracteres levanta `invalid_input` (C-NORM-8).
3. **Trim.** Tire os espaços das bordas (C-NORM-2). Se sobrar vazio, `invalid_input` (R2).
4. **Forma.** A string precisa casar com `^[0-9]+(\.[0-9]{1,2})?$` (R1, R19). Senão, `invalid_input` (R2).
5. **Partes.** `I` é o número antes do ponto (zeros à esquerda não contam). `C` são os centavos: os dígitos depois do ponto, com zero à direita até duas casas. Sem ponto, `C` = 0.
6. **Limite.** Se `I` é 1.000.000.000.000 ou mais, `out_of_range` (R16).
7. **Zero.** Se `I` = 0 e `C` = 0, o resultado é "zero reais" (R15). Se `I` = 0, pule para o passo 12.
8. **Classes.** Divida `I` em classes de três dígitos: bilhão, milhão, mil e unidades. Guarde só as classes com valor maior que zero, do maior para o menor.
9. **Cada classe.** Para cada classe de valor `v` (1 a 999):
   a. `v` por extenso: 100 vira "cem"; 101 a 199 vira "cento" + " e " + o resto; 200 a 999 vira a centena e, se sobra resto, " e " + o resto; 1 a 99 vira a dezena e, se sobra unidade, " e " + a unidade. Para 14 use `fourteen` (R9, R11, R13).
   b. Escala. Mil: `v` = 1 vira "mil" (sem "um"); senão "<v> mil". Milhão: `v` = 1 vira "um milhão"; senão "<v> milhões". Bilhão: o mesmo com "bilhão" e "bilhões". Unidades: sem escala (R10).
10. **Junção.** Entre duas classes seguidas, use " e " se a classe de baixo é a última classe e vale menos de 100 ou é centena redonda (100, 200, … 900). Senão, um espaço (R11).
11. **De.** Se a última classe é milhão ou bilhão, acrescente " de" (R12).
12. **Parte inteira e centavos.** Se `I` > 0, acrescente " " + "real" (se `I` = 1) ou "reais". Se `C` > 0, acrescente " e " + `C` por extenso (1 a 99) + " centavo" (`C` = 1) ou " centavos" (demais) (R6, R8). Se `I` = 0, o resultado é só a parte dos centavos.
13. **Forma final.** Minúsculas, uma palavra por espaço, sem vírgula (R17).

Exemplo com classes: `68529207037.00`. Classes: bilhão 68 ("sessenta e oito bilhões"), milhão 529 ("quinhentos e vinte e nove milhões"), mil 207 ("duzentos e sete mil"), unidades 37 ("trinta e sete"). Junção: bilhões para milhões, espaço; milhões para mil, espaço; mil para unidades, " e " (última classe, 37 < 100). Resultado: "sessenta e oito bilhões quinhentos e vinte e nove milhões duzentos e sete mil e trinta e sete reais".

Exemplo com "de": `1000000.50`. Classe milhão 1 ("um milhão"), última classe é milhão, então " de"; "reais"; centavos 50 (" e cinquenta centavos"). Resultado: "um milhão de reais e cinquenta centavos".

## Casos de borda

- `""` e `"   "`: `invalid_input` (R2). Convenção.
- `"1234,56"` e `"1.234,56"`: `invalid_input` (R1). Convenção.
- `"1234.5"`: vale como `1234.50` (R1). "mil duzentos e trinta e quatro reais e cinquenta centavos". Convenção.
- `"1234.567"` e `"1234.560"`: `invalid_input` (R2). Convenção, sem arredondamento, mesmo com zero no fim.
- `".50"`: `invalid_input` (R19). `"5."`: `invalid_input` (R1).
- `"-12.30"`: `invalid_input` (R14). Decisão pendente DEC-87 (ponto em aberto 4).
- `"0"` e `"0.00"`: "zero reais" (R15). Decisão pendente DEC-87 (ponto em aberto 4).
- `"0.01"`: "um centavo" (R5, R8). O singular de centavo é impresso em `lei-9069-1995`, sem "de".
- `"0.50"`: "cinquenta centavos", sem parte de reais (R6). Convenção: nenhuma fonte imprime esta forma.
- `"1"` e `"1.00"`: "um real" (R8). O singular de real não tem fonte lida.
- `"100"`: "cem reais" (R7, R9).
- `"101"`: "cento e um reais" (R9).
- `"1000"`: "mil reais" (R10).
- `"1001"`: "mil e um reais" (R11). `"1100"`: "mil e cem reais" (R11).
- `"2000100"`: "dois milhões e cem reais" (R11).
- `"1000000"`: "um milhão de reais" (R12).
- `"1500000"`: "um milhão e quinhentos mil reais" (R11, R12).
- `"1000001"`: "um milhão e um reais" (R11). O plural vem do valor inteiro, não da última classe.
- `"1001000"`: "um milhão e mil reais" (R10, R11).
- `"1000230"`: "um milhão duzentos e trinta reais" (R11).
- `"1230200"`: "um milhão duzentos e trinta mil e duzentos reais" (R11). O "e" só entra antes da última classe.
- `"999999999999.99"`: o maior valor aceito (R16). `"1000000000000"`: `out_of_range` (R16).
- `"١٢٣"` (dígitos árabe-índicos): `invalid_input` (C-NORM-4).
- `"\u00A0100.00\u00A0"`: "cem reais" (C-NORM-2).
- Cheque: a Res. CMN 5.071/2023, art. 3º, dispensa o extenso dos centavos em cheque com "e centavos acima". Esta função escreve os centavos quando há. Ver ponto em aberto 13.

## Exemplos

Os casos completos, com ids `currency.<função>.NNNN`, estão em `contract.json`. Esta tabela mostra todos os casos de `convertToWords` e de `format`, na mesma ordem, com a regra e a fonte de cada um. A coluna "Caso" dá só o sufixo do id.

| Caso | Entrada | Função | Resultado | Regras | Tipo de caso | Fonte |
|---|---|---|---|---|---|---|
| 0001 | `0` | convertToWords | `zero reais` | R15 | convention | Convenção: R15 |
| 0002 | `0.00` | convertToWords | `zero reais` | R15 | convention | Convenção: R15 |
| 0003 | `0.01` | convertToWords | `um centavo` | R5, R6, R8 | convention | Convenção: R8 |
| 0004 | `0.10` | convertToWords | `dez centavos` | R6 | derived | Regra R6, conferido com script |
| 0005 | `0.50` | convertToWords | `cinquenta centavos` | R6 | convention | Convenção: R6 |
| 0006 | `0.99` | convertToWords | `noventa e nove centavos` | R6, R11 | derived | Regra R6, conferido com script |
| 0007 | `1` | convertToWords | `um real` | R8 | derived | Regra R8, conferido com script |
| 0008 | `1.00` | convertToWords | `um real` | R8 | derived | Regra R8, conferido com script |
| 0009 | `1.01` | convertToWords | `um real e um centavo` | R6, R8 | derived | Regra R6, conferido com script |
| 0010 | `2` | convertToWords | `dois reais` | R6 | derived | Regra R6, conferido com script |
| 0011 | `3.41` | convertToWords | `três reais e quarenta e um centavos` | R6 | official | Res. CMN 5.071/2023, art. 10, § 1º, I |
| 0012 | `6.82` | convertToWords | `seis reais e oitenta e dois centavos` | R6 | official | Res. CMN 5.071/2023, art. 18, caput |
| 0013 | `34.33` | convertToWords | `trinta e quatro reais e trinta e três centavos` | R6 | official | LC 214/2025, art. 537, § 4º |
| 0014 | `157.87` | convertToWords | `cento e cinquenta e sete reais e oitenta e sete centavos` | R6, R9 | official | LC 214/2025, art. 537, § 4º |
| 0015 | `100.00` | convertToWords | `cem reais` | R7, R9 | official | Res. CMN 5.071/2023, art. 6º, caput |
| 0016 | `0100.00` | convertToWords | `cem reais` | R19 | convention | Convenção: R19 |
| 0017 | `\u00A0100.00\u00A0` | convertToWords | `cem reais` | R19 | convention | Convenção: C-NORM-2 |
| 0018 | `1234.5` | convertToWords | `mil duzentos e trinta e quatro reais e cinquenta centavos` | R1, R6 | derived | Regra R6, conferido com script |
| 0019 | `101` | convertToWords | `cento e um reais` | R9 | derived | Regra R9, conferido com script |
| 0020 | `110` | convertToWords | `cento e dez reais` | R9 | derived | Regra R9, conferido com script |
| 0021 | `180` | convertToWords | `cento e oitenta reais` | R9 | derived | Regra R9, conferido com script |
| 0022 | `200` | convertToWords | `duzentos reais` | R9 | derived | Regra R9, conferido com script |
| 0023 | `999` | convertToWords | `novecentos e noventa e nove reais` | R9, R11 | derived | Regra R11, conferido com script |
| 0024 | `100000` | convertToWords | `cem mil reais` | R9 | official | LC 214/2025, art. 259 |
| 0025 | `81000` | convertToWords | `oitenta e um mil reais` | R11 | official | LC 214/2025, art. 517, inciso V |
| 0026 | `1000` | convertToWords | `mil reais` | R10 | derived | Regra R10, conferido com script |
| 0027 | `1001` | convertToWords | `mil e um reais` | R10, R11 | derived | Regra R11, conferido com script |
| 0028 | `1100` | convertToWords | `mil e cem reais` | R11 | derived | Regra R11, conferido com script |
| 0029 | `1200` | convertToWords | `mil e duzentos reais` | R11 | secondary | dr-a18, A18, exemplo "mil e duzentos" |
| 0030 | `1230` | convertToWords | `mil duzentos e trinta reais` | R11 | secondary | dr-a18, A18, exemplo "mil duzentos e trinta" |
| 0031 | `1234.56` | convertToWords | `mil duzentos e trinta e quatro reais e cinquenta e seis centavos` | R6, R11 | derived | Regra R11, conferido com script |
| 0032 | `1500` | convertToWords | `mil e quinhentos reais` | R10, R11 | secondary | dr-a18, A18, exemplo "mil e quinhentos" |
| 0033 | `2000` | convertToWords | `dois mil reais` | R10, R18 | secondary | FEBRABAN FB-0061/2021, art. 21, item II |
| 0034 | `1000230` | convertToWords | `um milhão duzentos e trinta reais` | R11 | derived | Regra R11, conferido com script |
| 0035 | `1230200` | convertToWords | `um milhão duzentos e trinta mil e duzentos reais` | R11 | derived | Regra R11, conferido com script |
| 0036 | `2000100` | convertToWords | `dois milhões e cem reais` | R11 | derived | Regra R11, conferido com script |
| 0037 | `1001000` | convertToWords | `um milhão e mil reais` | R10, R11 | derived | Regra R11, conferido com script |
| 0038 | `1000001` | convertToWords | `um milhão e um reais` | R11 | derived | Regra R11, conferido com script |
| 0039 | `1000000` | convertToWords | `um milhão de reais` | R12 | official | LC 214/2025, art. 82, alínea a |
| 0040 | `2000000` | convertToWords | `dois milhões de reais` | R12 | official | Lei 15.321/2025, art. 12 |
| 0041 | `10000000` | convertToWords | `dez milhões de reais` | R12 | official | Lei 15.321/2025, art. 12 |
| 0042 | `1000000.50` | convertToWords | `um milhão de reais e cinquenta centavos` | R6, R12 | derived | Regra R12, conferido com script |
| 0043 | `1500000` | convertToWords | `um milhão e quinhentos mil reais` | R11, R12 | secondary | dr-a18, A18, exemplo "um milhão e quinhentos mil reais" |
| 0044 | `3600000` | convertToWords | `três milhões e seiscentos mil reais` | R11 | official | LC 214/2025, art. 164 |
| 0045 | `5000000000` | convertToWords | `cinco bilhões de reais` | R12 | official | Lei 15.321/2025, art. 3º |
| 0046 | `1200000000` | convertToWords | `um bilhão e duzentos milhões de reais` | R11, R12 | official | LC 214/2025, art. 484 |
| 0047 | `3800000000` | convertToWords | `três bilhões e oitocentos milhões de reais` | R11, R12 | official | LC 214/2025, art. 484 |
| 0048 | `68529207037` | convertToWords | `sessenta e oito bilhões quinhentos e vinte e nove milhões duzentos e sete mil e trinta e sete reais` | R11, R17 | official | Lei 15.321/2025, art. 2º, § 1º |
| 0049 | `999999999999.99` | convertToWords | `novecentos e noventa e nove bilhões novecentos e noventa e nove milhões novecentos e noventa e nove mil novecentos e noventa e nove reais e noventa e nove centavos` | R11, R16 | derived | Regra R11, conferido com script |
| 0050 | `1000000000000` | convertToWords | error `out_of_range` | R16 | convention | Convenção: R16 |
| 0051 | `1000000000000.00` | convertToWords | error `out_of_range` | R16 | convention | Convenção: R16 |
| 0052 | `14` | convertToWords | `quatorze reais` | R13 | derived | Regra R13, conferido com script |
| 0053 | `14` `{"fourteen": "catorze"}` | convertToWords | `catorze reais` | R13 | derived | Regra R13, conferido com script |
| 0054 | `114` `{"fourteen": "catorze"}` | convertToWords | `cento e catorze reais` | R13 | derived | Regra R13, conferido com script |
| 0055 | `1014` | convertToWords | `mil e quatorze reais` | R13 | derived | Regra R13, conferido com script |
| 0056 | `0.14` | convertToWords | `quatorze centavos` | R13 | derived | Regra R13, conferido com script |
| 0057 | `14.14` `{"fourteen": "catorze"}` | convertToWords | `catorze reais e catorze centavos` | R13 | derived | Regra R13, conferido com script |
| 0058 | `14` `{"fourteen": "quatorse"}` | convertToWords | error `invalid_argument` | R13 | convention | Convenção: C-OPT-2 |
| 0059 | `14` `{"foo": "x"}` | convertToWords | error `invalid_argument` | R13 | convention | Convenção: C-OPT-1 |
| 0060 | `""` | convertToWords | error `invalid_input` | R2 | convention | Convenção: C-ERR-1 |
| 0061 | `"   "` | convertToWords | error `invalid_input` | R2 | convention | Convenção: C-ERR-1 |
| 0062 | `1234,56` | convertToWords | error `invalid_input` | R1 | convention | Convenção: R1 |
| 0063 | `1.234,56` | convertToWords | error `invalid_input` | R1 | convention | Convenção: R1 |
| 0064 | `1234.567` | convertToWords | error `invalid_input` | R2 | convention | Convenção: R2 |
| 0065 | `1234.560` | convertToWords | error `invalid_input` | R2 | convention | Convenção: R2 |
| 0066 | `-12.30` | convertToWords | error `invalid_input` | R14 | convention | Convenção: R14 |
| 0067 | `.50` | convertToWords | error `invalid_input` | R19 | convention | Convenção: R19 |
| 0068 | `5.` | convertToWords | error `invalid_input` | R19 | convention | Convenção: R19 |
| 0069 | `1e3` | convertToWords | error `invalid_input` | R1 | convention | Convenção: R1 |
| 0070 | `١٢٣` | convertToWords | error `invalid_input` | R1 | convention | Convenção: C-NORM-4 |
| 0071 | `1234` | convertToWords | error `invalid_input` | R1 | convention | Convenção: C-NORM-1 |
| 0001 | `100` | format | `R$ 100,00` | R3 | secondary | dr-a18, A18, modelo de cheque |
| 0002 | `3.41` | format | `R$ 3,41` | R3 | secondary | dr-a18, A18, modelo de cheque |
| 0003 | `1234.56` | format | `R$ 1.234,56` | R3, R4 | derived | Regra R3, conferido com script |
| 0004 | `1234,56` | format | error `invalid_input` | R1 | convention | Convenção: R1 |
| 0005 | `1234.567` | format | error `invalid_input` | R2 | convention | Convenção: R2 |
| 0006 | `""` | format | error `invalid_input` | R2 | convention | Convenção: C-ERR-1 |
| 0007 | `0100` | format | `R$ 100,00` | R19 | convention | Convenção: R19 |
| 0008 | `0000` | format | `R$ 0,00` | R19 | convention | Convenção: R19 |
| 0009 | `.50` | format | error `invalid_input` | R19 | convention | Convenção: R19 |
| 0072 | `R$ 1.234,56` | parse | `1234.56` | R20, R21, R22 | convention | Convenção: R20 a R22 |
| 0073 | `1234,56` | parse | `1234.56` | R20, R22 | convention | Convenção: R20 |
| 0074 | `0,50` | parse | `0.50` | R20, R22 | convention | Convenção: R22 |
| 0075 | `R$100,00` | parse | error `invalid_input` | R20 | convention | Convenção: R20 (sem espaço depois de `R$`) |
| 0076 | `1234,5` | parse | error `invalid_input` | R20 | convention | Convenção: R20 (duas casas) |
| 0077 | `1234.56` | parse | error `invalid_input` | R20 | convention | Convenção: R20 (só vírgula decimal) |
| 0078 | `1.23,45` | parse | error `invalid_input` | R21 | convention | Convenção: R21 |
| 0079 | `-R$ 1,00` | parse | error `invalid_input` | R23 | convention | Convenção: R23 |

Tipos de caso (C-PROV-3): `official` vem de texto impresso em fonte Tier 1 (o texto em PT é a fonte). `secondary` vem de fonte Tier 2 ou de exemplo impresso em lei que não foi lido por inteiro. `derived` foi calculado pelo script de conferência a partir da regra citada. `convention` segue a convenção indicada. Nenhum caso é `model`.

Diferença de pontuação: a Lei 15.321/2025 imprime vírgula entre classes (caso 0048 de `convertToWords`). Os casos aqui não têm vírgula (R17). Os valores em palavra são os mesmos.

## Pontos em aberto

1. **Tipo de entrada. Fechado.** A entrada é string decimal, tipo `decimal` do contract-format §5. Centavos inteiros (`123456`) ficam de fora.
2. **Valor máximo (`out_of_range`). Decisão pendente DEC-87.** Nenhuma fonte fixa limite. Recomendação: parte inteira abaixo de 1.000.000.000.000 (R16). Alternativas: incluir a escala "trilhão" (10^12, que não aparece em fonte lida) ou um limite menor. Em aberto: qual limite?
3. **Singular (R8).** "um centavo" é impresso em `lei-9069-1995` art. 25, § 2º, com "de REAL". Adotamos "um centavo", como no modelo de cheque (sem "de" na unidade). "um real" não tem fonte lida. Em aberto: qual gramática citável dá "um real"? E confirmar que o "de" da lei fica de fora.
4. **Negativo e zero (R14, R15). Decisão pendente DEC-87.** Recomendação: `-12.30` levanta `invalid_input`; zero vira "zero reais". Alternativa para zero: `invalid_input`, já que cheque não tem valor zero. Em aberto: confirmar as duas regras. Para `format`, a proposta antiga (`-R$ 12,30`) continua em aberto, à parte.
5. **Milhar e espaço (R4).** Ponto em aberto da função `format`, sem mudança. `lc-214-2025` imprime "R$ 1.000.000,00", o que confirma o ponto de milhar. O tipo de espaço segue em aberto.
6. **Flexão feminina (R18).** Para moeda não se aplica: reais e centavos são masculinos. Em aberto: confirmar que a flexão fica fora de `currency`. As formas femininas dos numerais estão em `number.convertToWords` (opção `gender`, DEC-137).
7. **Opção `fourteen` (R13).** Nome proposto `fourteen`, valores `quatorze` (padrão) e `catorze`. Em aberto: confirmar o nome. `catorze` aparece impresso em `bcb-manual-dict` ("catorze dias"), fora de valor monetário.
8. **Fonte da gramática (R9 a R13).** `dr-a18` cita "ABL / Gramática normativa" sem título nem página. Os exemplos impressos em atos (`lc-214-2025`, `lei-15321-2025`, `res-cmn-5071-2023`) confirmam as formas, mas não enunciam as regras. R9 a R13 ficam `consensus` com status `cited` até haver citação exata.
9. **Textos lidos nesta revisão.** Lei 9.069/1995 art. 1º, §§ 1º, 2º e 5º, e art. 25, § 2º; Lei 7.357/1985 art. 12; Resolução CMN 5.071/2023 art. 2º, V, art. 3º, art. 6º, art. 10, § 1º, I, e art. 18; Decreto 12.002/2024 art. 11, item 2.3; LC 214/2025 e Lei 15.321/2025 (só os exemplos impressos). Nenhum enuncia o algoritmo. A Lei 7.357 art. 12 só diz que o extenso prevalece em caso de divergência.
10. **Casas decimais acima de duas (R2). Decisão pendente DEC-87.** Recomendação: `invalid_input`, sem arredondamento. A Lei 9.069/1995 art. 1º, § 5º, deixa desprezar frações abaixo do centavo só em mercados de valores, câmbio, UFIR e cálculos específicos, "ao final dos cálculos". Não é regra para escrever um valor. Em aberto: confirmar.
11. **`currency.parse` (DEC-138).** A saída é string decimal com duas casas (`1234.50`, R22). A entrada é a forma de exibição de `format` (R20), com `R$` opcional e pontos de milhar opcionais. Em aberto: confirmar que `R$1.234,56` (sem espaço) continua inválido, e que a forma sem pontos `1234,56` é aceita.
12. **Vírgula entre classes (R17). Convenção.** A Lei 15.321/2025 art. 2º, § 1º, escreve "sessenta e oito bilhões, quinhentos e vinte e nove milhões, duzentos e sete mil e trinta e sete reais". Nossa forma não usa vírgula. As palavras são as mesmas. Em aberto: confirmar a forma sem vírgula.
13. **Dispensa de centavos no cheque. Nota, sem decisão.** A Res. CMN 5.071/2023, art. 3º, dispensa o extenso dos centavos em cheque com "e centavos acima" ou com o valor integral em algarismos. Essa regra é do formulário do cheque. Esta função escreve os centavos quando há. Quem monta o cheque decide.
