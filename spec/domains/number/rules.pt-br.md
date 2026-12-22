# Número por extenso (`number`)

> Catálogo (gerado, não editar): família `words-and-text` · `number.convertToWords` (consensus, cited, ainda sem contrato)
>
> Este texto em PT-BR é o normativo (C-DOC-1). Deve ter os mesmos ids de regra que `rules.en.md`.

## O que é

Escreve um número inteiro em palavras do português do Brasil: `1205` vira "mil duzentos e cinco". É a parte inteira de `currency.convertToWords` sem as palavras de dinheiro (sem "real", sem centavos, sem "de"), mais as formas femininas que o dinheiro não usa (o currency R18 aponta para cá). Nenhum ato fixa as palavras. A gramática normativa (ABL) fixa as formas, e o texto da gramática não está arquivado. Por isso, as regras são consenso que cita o `dr-a18`.

## Fontes

| Id | Fonte | Tier | Localização | Status | Notas |
|---|---|---|---|---|---|
| `dr-a18` | Compilação de pesquisa secundária (dez. 2026), seção A18 (Valor por extenso em português) | 2 | A18, último parágrafo (cinco regras gramaticais, flexão feminina, "quatorze") | read | Arquivada em `spec/evidence/dr/dr-a18.txt`. Cita "consenso gramatical (ABL / Gramática normativa)" sem título nem página. Não lemos a gramática. |
| `lc-214-2025` | Lei Complementar 214/2025, exemplos impressos | 1 | art. 259 ("cem mil reais") | read | Só exemplos impressos de valores. Confirmam as formas "cem" e "mil". Não enunciam regra. |
| `lei-15321-2025` | Lei 15.321/2025, exemplo impresso | 1 | art. 2 §1 ("sessenta e oito bilhões ... trinta e sete reais") | read | Só exemplo impresso. Confirma o "e" entre classes. Não enuncia regra. |

O que as fontes **não** resolvem: as regras da gramática (a gramática é citada, não lida), as formas femininas (só o `dr-a18` as dá) e o limite da função. Cada um está marcado nas regras abaixo.

## Funções

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `number.convertToWords` | convert | `(value: string, options?) -> string` | `gender: "masculine" \| "feminine" = "masculine"` (R8); `fourteen: "quatorze" \| "catorze" = "quatorze"` (R9) | `invalid_input` (R1, R2), `out_of_range` (R10), `invalid_argument` (opção com valor errado ou chave desconhecida, C-OPT-1, C-OPT-2) |

## Normalização

- O valor é uma string de dígitos ASCII, na mesma forma do `currency.R1` sem o ponto: `0`, `1205`, `0120` (R1). Sem sinal, sem ponto, sem separadores, sem espaço dentro. Antes de tudo vale o C-NORM-2 (trim). Vale o C-NORM-4 (dígitos ASCII só).
- Zeros à esquerda não mudam o valor: `0120` é `120` (R1).
- Não há forma canônica do C-NORM-6: a saída é texto, não um identificador.

## Regras

| Id da regra | Enunciado | Vale para | Fonte (id + localização) | Proveniência | Status |
|---|---|---|---|---|---|
| `number.R1` | O valor é só dígitos ASCII, depois do trim. Valor vazio, ou qualquer outro caractere (sinal, ponto, vírgula, espaço no meio), levanta `invalid_input` | convertToWords | C-NORM-2, C-NORM-4; convenção (forma como `currency.R1`) | convention | - |
| `number.R2` | O valor tem no máximo o limite do C-NORM-8 (256 pontos de código). Valor maior levanta `invalid_input` antes de qualquer outro trabalho | convertToWords | C-NORM-8 | convention | - |
| `number.R3` | `0` (e qualquer valor só de zeros) vira "zero" | convertToWords | Convenção. Nenhuma fonte trata o zero de número simples | convention | - |
| `number.R4` | O valor é dividido em classes de três dígitos, da unidade para cima: unidades, mil, milhão, bilhão. Classe de valor 0 não se escreve. Cada classe de valor `v` (1 a 999) é escrita pelas regras R5 e R6 | convertToWords | `dr-a18` (gramática, consenso); `lc-214-2025` art. 259 | consensus | cited |
| `number.R5` | Dentro de uma classe: "cem" para exatamente 100 ("cem"); "cento" antes de dezena ou unidade ("cento e um"); as centenas de 200 a 900 têm palavra própria ("duzentos", "trezentos", "quatrocentos", "quinhentos", "seiscentos", "setecentos", "oitocentos", "novecentos"); dezenas e unidades têm palavra própria; "e" entre centena, dezena e unidade ("duzentos e trinta e cinco"); "quatorze" ou "catorze" pela opção `fourteen` (R9) | convertToWords | `dr-a18` (gramática, consenso); `res-cmn-5071-2023` art. 6 (cem) | consensus | cited |
| `number.R6` | Entre duas classes vizinhas, "e" antes da última classe só quando ela é menor que 100 ou centena redonda (100, 200, … 900). Caso contrário, um espaço: "mil e duzentos", "mil duzentos e trinta". "mil" nunca leva "um" antes: "mil", "mil e quinhentos" | convertToWords | `dr-a18` (gramática, consenso); `lc-214-2025` art. 259 e art. 537 §4 (impresso) | consensus | cited |
| `number.R7` | Escalas: "mil" (1 000), "milhão" ou "milhões" (1 000 000), "bilhão" ou "bilhões" (1 000 000 000). "um" fica antes de "milhão" e "bilhão" ("um milhão", "dois bilhões"). Plural pelo valor da classe. Número simples não leva "de" ("um milhão e quinhentos mil") | convertToWords | `dr-a18` (gramática, consenso); `lei-15321-2025` art. 2 §1 (exemplo impresso, "bilhões", "milhões") | consensus | cited |
| `number.R8` | Opção `gender` (padrão `masculine`). `feminine` troca "um" por "uma" e "dois" por "duas", e as centenas de 200 a 900 pelas formas femininas ("duzentas", "trezentas", "quatrocentas", "quinhentas", "seiscentas", "setecentas", "oitocentas", "novecentas"), só na classe das unidades e na classe de mil. "milhão" e "bilhão" ficam masculinos: "um milhão", "dois milhões". Feminino: "duas mil", "duzentas mil". A opção é nomeada aqui (DEC-137) | convertToWords | `dr-a18` (flexão feminina, "duas mil, duzentas, mantendo milhão/bilhão no masculino"); DEC-137 (nome da opção) | consensus | cited |
| `number.R9` | Opção `fourteen` (padrão `quatorze`). `catorze` é a outra grafia aceita. Troca a grafia de 14 em toda classe: "quatorze", "cento e quatorze", "mil e quatorze". Outro valor levanta `invalid_argument` | convertToWords | `dr-a18` ("quatorze" como padrão, "catorze" como opção configurável); mesma opção do `currency.R13` | consensus | cited |
| `number.R10` | O valor deve ser menor que 1 000 000 000 000 (`10^12`). Valor de `10^12` ou mais levanta `out_of_range`. Não há escala "trilhão" | convertToWords | Convenção, o mesmo limite do `currency.R16` (DEC-87). Nenhuma fonte fixa limite | convention | - |
| `number.R11` | O resultado é minúsculo, uma palavra por espaço (U+0020), sem vírgula, sem hífen, sem espaço no início ou no fim. "e" é uma palavra como as outras | convertToWords | Convenção, igual ao `currency.R17`; `res-cmn-5071-2023` art. 10 §1 I (forma impressa) | convention | - |

Exemplos trabalhados (R4 a R8):

- `1205`: classes 1 (mil) e 205 (unidades). 205 é maior que 100 e não é centena redonda, então junta com espaço depois de "mil", e o "e" vai entre 200 e 5 (R6, R5): "mil duzentos e cinco".
- `2000` masculino: "dois mil". Feminino: "duas mil" (R8).
- `1000000`: "um milhão" (R7).
- `1500000`: "um milhão e quinhentos mil" (R6, R7): a última classe (500 mil) é redonda, então entra com "e".
- `200`: masculino "duzentos", feminino "duzentas" (R8).
- `14` com `fourteen: "catorze"`: "catorze" (R9).

## Casos de borda

- `""` e `"   "`: `invalid_input` (R1).
- `"-5"`, `"5.0"` e `"1,000"`: `invalid_input` (R1).
- `"０"` (dígito de largura cheia): `invalid_input` (R1, C-NORM-4).
- `"0"` e `"000"`: "zero" (R3).
- `"0120"`: "cento e vinte" (R1, zeros à esquerda).
- `"100"`: "cem", não "cento" (R5).
- `"101"`: "cento e um" (R5).
- `"1000"`: "mil", sem "um" (R6).
- `"1001"`: "mil e um" (R6).
- `"999999999999"`: o maior valor válido (R10).
- `"1000000000000"`: `out_of_range` (R10).
- `"2000000"` com `gender: "feminine"`: "dois milhões" (R8, milhão fica masculino).

## Exemplos

| Entrada | Função | Resultado | Regras | Tipo de fonte do caso | Fonte |
|---|---|---|---|---|---|
| `"0"` | convertToWords | `"zero"` | R3 | convention | R3 |
| `"14"` | convertToWords | `"quatorze"` | R5, R9 | secondary | `dr-a18` (gramática, consenso) |
| `"100"` | convertToWords | `"cem"` | R5 | secondary | `res-cmn-5071-2023` art. 6 (impresso "cem") |
| `"101"` | convertToWords | `"cento e um"` | R5 | derived | R5 |
| `"1000"` | convertToWords | `"mil"` | R7 | derived | R7 |
| `"1205"` | convertToWords | `"mil duzentos e cinco"` | R5, R6 | derived | R5, R6 |
| `"1000000"` | convertToWords | `"um milhão"` | R7 | derived | R7 |
| `"1500000"` | convertToWords | `"um milhão e quinhentos mil"` | R6, R7 | secondary | `lei-15321-2025` art. 2 §1 (forma impressa) |
| `"2000"` com `gender: "feminine"` | convertToWords | `"duas mil"` | R8 | secondary | `dr-a18` (feminino) |
| `"200"` com `gender: "feminine"` | convertToWords | `"duzentas"` | R8 | secondary | `dr-a18` (feminino) |
| `"14"` com `fourteen: "catorze"` | convertToWords | `"catorze"` | R9 | secondary | `dr-a18` (opção) |
| `"1000000000000"` | convertToWords | `out_of_range` | R10 | convention | R10 |

Propriedade: a palavra de `n` só tem letras minúsculas e espaços (R11).

## Pontos em aberto

1. **Gramática não lida (DEC-137).** R4 a R9 se apoiam no `dr-a18` (consenso) e em exemplos impressos. A gramática ABL não está arquivada, então toda regra de gramática fica `cited`. Em aberto: arquivar a gramática e ler as seções de numerais e de "e" entre classes.
2. **Alcance do feminino (R8).** O feminino vale só para as classes de unidades e de mil. Em aberto: confirmar, e se a opção `gender` é mesmo necessária, ou se dinheiro e número devem ter uma grafia só.
3. **Limite (R10).** `10^12` é igual ao `currency.R16` (DEC-87). Em aberto: a mesma pergunta do DEC-87 (trilhão ou um limite menor).
4. **Zero (R3).** Nenhuma fonte trata o zero de número simples. Em aberto: confirmar "zero".
5. **Plural de "milhão" em composto (R7).** "um milhão" e "dois milhões" seguem os exemplos impressos. Em aberto: confirmar com a gramática quando for lida.
