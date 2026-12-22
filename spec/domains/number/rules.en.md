# Number in words (`number`)

> Catalog (generated, do not edit): family `words-and-text` · `number.convertToWords` (consensus, cited, no contract yet)
>
> PT-BR is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.

## What it is

Writes a whole number in Brazilian Portuguese words: `1205` becomes "mil duzentos e cinco". It is the integer part of `currency.convertToWords` with the money words removed (no "real", no centavos, no "de"), plus the feminine forms that money does not use (currency R18 points here). No act sets the words. Portuguese grammar does: the normative grammar (ABL) fixes the forms, and the grammar text is not archived, so the rules are consensus that cites `dr-a18`.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `dr-a18` | Secondary research compilation (Dec 2026), section A18 (Valor por extenso em português) | 2 | A18, last paragraph (five grammar rules, feminine inflection, "quatorze") | read | Archived in `spec/evidence/dr/dr-a18.txt`. Cites "consenso gramatical (ABL / Gramática normativa)" with no title and no page. We have not read the grammar. |
| `lc-214-2025` | Lei Complementar 214/2025, printed examples | 1 | art. 259 ("cem mil reais") | read | Printed money examples only. They confirm "cem" and "mil" forms. They state no rule. |
| `lei-15321-2025` | Lei 15.321/2025, printed example | 1 | art. 2 §1 ("sessenta e oito bilhões ... trinta e sete reais") | read | Printed example only. It confirms "e" between classes. It states no rule. |

What the sources do **not** settle: the grammar rules themselves (the grammar is cited, not read), the feminine forms (only `dr-a18` gives them), and the limit of the function. Each is marked in the rules below.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `number.convertToWords` | convert | `(value: string, options?) -> string` | `gender: "masculine" \| "feminine" = "masculine"` (R8); `fourteen: "quatorze" \| "catorze" = "quatorze"` (R9) | `invalid_input` (R1, R2), `out_of_range` (R5), `invalid_argument` (option with a wrong value or unknown key, C-OPT-1, C-OPT-2) |

## Normalisation

- The value is a string of ASCII digits, the same shape as `currency.R1` without the point: `0`, `1205`, `0120` (R1). No sign, no point, no separators, no spaces inside. C-NORM-2 (trim) applies first. C-NORM-4 (ASCII digits only) applies.
- Leading zeros do not change the value: `0120` is `120` (R1).
- No C-NORM-6 canonical form: the output is words, not an identifier.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `number.R1` | The value is ASCII digits only, after trim. An empty value, or any other character (sign, point, comma, space inside), raises `invalid_input` | convertToWords | C-NORM-2, C-NORM-4; convention (shape as `currency.R1`) | convention | - |
| `number.R2` | The value has at most the length of the cap of C-NORM-8 (256 code points). A longer value raises `invalid_input` before any other work | convertToWords | C-NORM-8 | convention | - |
| `number.R3` | `0` (and any value of only zeros) becomes "zero" | convertToWords | Convention. No source covers zero for a plain number | convention | - |
| `number.R4` | The value is split into three-digit classes, from the units up: units, mil, milhão, bilhão. A class of value 0 is not written. Each class of value `v` (1 to 999) is written by R5 and R6 | convertToWords | `dr-a18` (grammar, consensus); `lc-214-2025` art. 259 | consensus | cited |
| `number.R5` | Inside a class: "cem" for exactly 100 ("cem"); "cento" before a ten or a unit ("cento e um"); hundreds 200 to 900 are their own words ("duzentos", "trezentos", "quatrocentos", "quinhentos", "seiscentos", "setecentos", "oitocentos", "novecentos"); the tens and units are their own words; "e" between hundreds, tens and units ("duzentos e trinta e cinco"); "quatorze" or "catorze" by option `fourteen` (R9) | convertToWords | `dr-a18` (grammar, consensus); `res-cmn-5071-2023` art. 6 (cem) | consensus | cited |
| `number.R6` | Between two adjacent classes, "e" before the last class only when that class is below 100 or a round hundred (100, 200, … 900). Otherwise one space: "mil e duzentos", "mil duzentos e trinta". "mil" never takes "um" before it: "mil", "mil e quinhentos" | convertToWords | `dr-a18` (grammar, consensus); `lc-214-2025` art. 259 and art. 537 §4 (printed) | consensus | cited |
| `number.R7` | Scales: "mil" (1 000), "milhão" or "milhões" (1 000 000), "bilhão" or "bilhões" (1 000 000 000). "um" stays before "milhão" and "bilhão" ("um milhão", "dois bilhões"). Plural by the class value. No "de" is written in a plain number ("um milhão e quinhentos mil") | convertToWords | `dr-a18` (grammar, consensus); `lei-15321-2025` art. 2 §1 (printed example, "bilhões", "milhões") | consensus | cited |
| `number.R8` | Option `gender` (default `masculine`). `feminine` changes "um" to "uma" and "dois" to "duas", and the hundreds 200 to 900 to their feminine forms ("duzentas", "trezentas", "quatrocentas", "quinhentas", "seiscentas", "setecentas", "oitocentas", "novecentas"), in the units class and the mil class only. "milhão" and "bilhão" stay masculine: "um milhão", "dois milhões". Feminine: "duas mil", "duzentas mil". The option is named here (DEC-137) | convertToWords | `dr-a18` (feminine inflection, "duas mil, duzentas, mantendo milhão/bilhão no masculino"); DEC-137 (option name) | consensus | cited |
| `number.R9` | Option `fourteen` (default `quatorze`). `catorze` is the other allowed spelling. It changes the spelling of 14 in every class: "quatorze", "cento e quatorze", "mil e quatorze". Another value raises `invalid_argument` | convertToWords | `dr-a18` ("quatorze" as standard, "catorze" as a configurable option); same option as `currency.R13` | consensus | cited |
| `number.R10` | The value must be below 1 000 000 000 000 (`10^12`). A value of `10^12` or more raises `out_of_range`. No "trilhão" scale | convertToWords | Convention, the same limit as `currency.R16` (DEC-87). No source sets a limit | convention | - |
| `number.R11` | The result is lower case, one word per space (U+0020), no comma, no hyphen, no space at the start or end. "e" is a word like the others | convertToWords | Convention, same as `currency.R17`; `res-cmn-5071-2023` art. 10 §1 I (printed form) | convention | - |

Worked examples (R4 to R8):

- `1205`: classes 1 (mil) and 205 (units). 205 is above 100 and not a round hundred, so it joins with a space after "mil", and the "e" goes between 200 and 5 (R6, R5): "mil duzentos e cinco".
- `2000` masculine: "dois mil". Feminine: "duas mil" (R8).
- `1000000`: "um milhão" (R7).
- `1500000`: "um milhão e quinhentos mil" (R6, R7): the last class (500 mil) is round, so "e" joins it.
- `200`: masculine "duzentos", feminine "duzentas" (R8).
- `14` with `fourteen: "catorze"`: "catorze" (R9).

## Edge cases

- `""` and `"   "`: `invalid_input` (R1).
- `"-5"` and `"5.0"` and `"1,000"`: `invalid_input` (R1).
- `"０"` (fullwidth digit): `invalid_input` (R1, C-NORM-4).
- `"0"` and `"000"`: "zero" (R3).
- `"0120"`: "cento e vinte" (R1 leading zeros).
- `"100"`: "cem", not "cento" (R5).
- `"101"`: "cento e um" (R5).
- `"1000"`: "mil", no "um" (R6).
- `"1001"`: "mil e um" (R6).
- `"999999999999"`: the largest valid value (R10).
- `"1000000000000"`: `out_of_range` (R10).
- `"2000000"` with `gender: "feminine"`: "dois milhões" (R8, milhão stays masculine).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `"0"` | convertToWords | `"zero"` | R3 | convention | R3 |
| `"14"` | convertToWords | `"quatorze"` | R5, R9 | secondary | `dr-a18` (grammar, consensus) |
| `"100"` | convertToWords | `"cem"` | R5 | secondary | `res-cmn-5071-2023` art. 6 (printed "cem") |
| `"101"` | convertToWords | `"cento e um"` | R5 | derived | R5 |
| `"1000"` | convertToWords | `"mil"` | R7 | derived | R7 |
| `"1205"` | convertToWords | `"mil duzentos e cinco"` | R5, R6 | derived | R5, R6 |
| `"1000000"` | convertToWords | `"um milhão"` | R7 | derived | R7 |
| `"1500000"` | convertToWords | `"um milhão e quinhentos mil"` | R6, R7 | secondary | `lei-15321-2025` art. 2 §1 (printed form) |
| `"2000"` with `gender: "feminine"` | convertToWords | `"duas mil"` | R8 | secondary | `dr-a18` (feminine) |
| `"200"` with `gender: "feminine"` | convertToWords | `"duzentas"` | R8 | secondary | `dr-a18` (feminine) |
| `"14"` with `fourteen: "catorze"` | convertToWords | `"catorze"` | R9 | secondary | `dr-a18` (option) |
| `"1000000000000"` | convertToWords | `out_of_range` | R10 | convention | R10 |

Propriedade: a palavra de `n` só contém letras minúsculas e espaços (R11).

## Open points

1. **Grammar not read (DEC-137).** R4 to R9 rest on `dr-a18` (consensus) and printed examples. The ABL grammar is not archived, so every grammar rule stays `cited`. Open: archive the grammar and read the sections for numerals and "e" between classes.
2. **Feminine scope (R8).** Feminine applies to the units and mil classes only. Open: confirm, and whether a `gender` value is needed at all, or whether money and numbers should share one spelling.
3. **Limit (R10).** `10^12` matches `currency.R16` (DEC-87). Open: the same question as DEC-87 (trilhão or a smaller limit).
4. **Zero (R3).** No source covers zero for a plain number. Open: confirm "zero".
5. **Plural of "milhão" in a compound (R7).** "um milhão" and "dois milhões" follow the printed examples. Open: confirm with the grammar when it is read.
