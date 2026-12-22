# Currency (`currency`)

> Catalog (generated, do not edit): family `words-and-text` · `currency.convertToWords` (consensus, cited), `currency.format` (consensus, cited), `currency.parse` (consensus, cited, no contract yet)
>
> PT-BR is normative (C-DOC-1). Both files carry the same rule ids.

## What it is

Brazilian real amounts as text. There are two forms: the display form (`R$ 1.234,56`) and the amount in words (`mil duzentos e trinta e quatro reais e cinquenta e seis centavos`), used on cheques and in contract text. Lei 9.069/1995 defines the real and the centavo. No act defines the words algorithm: the acts cited show the form by example, but do not state it. The grammar comes from a consensus source (Tier 2). The display form comes from the cheque model in Resolução CMN 5.071/2023, as `dr-a18` cites it.

The words in the Results column are Portuguese, because the output is Portuguese in every language.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `lei-9069-1995` | Lei 9.069/1995 | 1 | art. 1, § 2 (centavo); art. 25, § 2 ("R$ 0,01 (um centavo de REAL)"); art. 1, § 5 (fractions) | read | Defines the real and the centavo. Does not define words. The "de REAL" form in art. 25, § 2 is not copied (open point 3). The symbol `R$` appears in art. 1, § 1 |
| `lei-7357-1985` | Lei 7.357/1985 (Cheque Law) | 1 | art. 12 | read | Text (Portuguese): "Feita a indicação da quantia em algarismos e por extenso, prevalece esta no caso de divergência." (When the amount is written in figures and in words, the words prevail in case of conflict.) Only says which form prevails. Does not define grammar |
| `res-cmn-5071-2023` | Resolução CMN 5.071, of 26/04/2023 | 1 | art. 2, V; art. 3; art. 6, caput ("R$100,00 (cem reais)"); art. 10, § 1, I ("R$3,41 (três reais e quarenta e um centavos)"); art. 18, caput ("R$6,82 (seis reais e oitenta e dois centavos)") | read | Read in `res-cmn-5071-2023.json`. Printed examples and the cheque form only: does not state the grammar. Art. 3: see open point 13 |
| `lc-214-2025` | Lei Complementar 214/2025 | 1 | arts. 82, alínea a; 164; 259; 484; 517, inciso V; 537, § 4 (printed examples) | read | Only the printed examples checked. Does not state the grammar |
| `lei-15321-2025` | Lei 15.321/2025 | 1 | art. 2, § 1; art. 3; art. 12 (printed examples) | read | Printed examples only. Puts a comma between classes (open point 12) |
| `decreto-12002-2024` | Decreto 12.002/2024 | 1 | art. 11, list on number spelling, item 2.3 | read | In federal acts, a monetary value is written in figures followed by the words in brackets. Does not change this function's algorithm |
| `febraban-fb-0061-2021` | FEBRABAN collection convention FB-0061/2021 | 2 | art. 21, item II ("R$ 2.000,00 (dois mil reais)") | read | Tier 2. Printed example only, used as `secondary` |
| `dr-a18` | Secondary research compilation, section A18 | 2 | Section A18 | read | Source of the grammar rules (ABL, Tier 2) and of the `secondary` examples. Names no grammar book or page. Cites feminine inflection in general (R18) |

What the sources do **not** settle: none states the words algorithm, the singular form "um real", zero, a negative amount, or a maximum. Those parts are convention or pending decisions.

Wrong citations: none for this function. Do not use Lei 9.069/1995 as a source for words rules. It defines only the real and the centavo.

## Functions

| Id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `currency.format` | format | `(value: string) -> string` | none | `invalid_input` |
| `currency.convertToWords` | convert | `(value: decimal, options?) -> string` | `fourteen: "quatorze" \| "catorze" = "quatorze"` (R13) | `invalid_input` (R1, R2, R19), `out_of_range` (R16), `invalid_argument` (option with a wrong value or unknown key, C-OPT-1, C-OPT-2) |
| `currency.parse` | parse | `(value: string) -> string` | none | `invalid_input` (R20, R23) |

`decimal` is the decimal string of contract-format §5 (`"1234.56"`). It is not a floating-point number.

## Normalisation

- **The input is text**, never a floating-point number (rule R1).
- C-NORM-2 (trim, includes U+00A0) and C-NORM-4 (ASCII digits `0`-`9` only) apply.
- No input separator. `.` is the decimal point. Comma as decimal mark and thousands dots are not accepted in input (R1, R2).
- In `convertToWords` the order is: options, the 256-character cap (C-NORM-8), trim, shape (R1, R19), value limit (R16). `format` uses the same order, with no options and no value limit.
- Display form: `R$ ` + integer with `.` every three digits + `,` + always two digits (R3, R4).
- Words form: lower case, no leading zeros, no initial capital, words separated by one space, no comma (R17).

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `currency.R1` | The input is a decimal string: ASCII digits, an optional point, and one or two digits after it (`1234`, `1234.5`, `1234.56`). Decimal comma, thousands dots and other characters are invalid | format, convertToWords | C-NORM-2, C-NORM-4; type `decimal` (contract-format §5) | convention | - |
| `currency.R2` | An empty input, a wrong shape or more than two decimal places raises `invalid_input`. Nothing is rounded | format, convertToWords | C-ERR-1 (`invalid_input`); open point 10 | convention | - |
| `currency.R3` | `format` writes `R$ ` followed by the value with a decimal comma and two digits: `100` becomes `R$ 100,00`; `3.41` becomes `R$ 3,41` | format, parse | `lc-214-2025` art. 537, § 4 (printed `R$ 34,33` and `R$ 157,87`, with a space after `R$`), via `dr-a18` | consensus | cited |
| `currency.R4` | Thousands grouped by `.` every three digits (`1.234,56`). One space (U+0020) between `R$` and the number | format | Convention. Thousands dot printed in `lc-214-2025` ("R$ 1.000.000,00"); type of space: open point 5 | convention | - |
| `currency.R5` | One real has 100 centavos. The centavo is one hundredth of the real | convertToWords | `lei-9069-1995` art. 1, § 2 | official | read |
| `currency.R6` | `convertToWords` writes the integer part in words, followed by "real" (integer value 1) or "reais" (other values). If there are centavos (1 to 99), it adds " e " and the centavos in words with "centavo" (1) or "centavos" (other values). With no integer part, only the centavos: "cinquenta centavos" | convertToWords | `res-cmn-5071-2023` art. 10, § 1, I and art. 18, caput (printed examples); `lc-214-2025` art. 537, § 4; `lei-7357-1985` art. 12 (precedence only, not the form) | consensus | cited |
| `currency.R7` | With no centavos there is no centavos part: `100` becomes "cem reais" | convertToWords | `res-cmn-5071-2023` art. 6, caput ("R$100,00 (cem reais)") | consensus | cited |
| `currency.R8` | Singular: "um real" (integer value 1) and "um centavo" (1 centavo). "um centavo" is printed in `lei-9069-1995` art. 25, § 2, with "de REAL", which we do not copy (open point 3). No source read gives "um real" | convertToWords | `lei-9069-1995` art. 25, § 2 ("um centavo" only); "um real": none | convention | unconfirmed |
| `currency.R9` | "cem" for exactly 100 inside a class ("cem reais", "cem mil reais"). "cento" before a ten or a unit ("cento e um", "cento e cinquenta e sete") | convertToWords | `res-cmn-5071-2023` art. 6; `lc-214-2025` art. 259 ("cem mil reais") and art. 537, § 4 ("cento e cinquenta e sete reais"); `dr-a18` (grammar, ABL, Tier 2) | consensus | cited |
| `currency.R10` | No "um" before "mil" ("mil reais", "mil e quinhentos reais"). "um" stays before "milhão" and "bilhão" ("um milhão de reais") | convertToWords | `dr-a18` (grammar ABL, Tier 2) | consensus | cited |
| `currency.R11` | Inside each class (units, mil, milhão, bilhão), "e" between hundreds, tens and units ("duzentos e trinta"). Between classes, "e" only before the last non-zero class, and only when that class is below 100 or a round hundred (100, 200, … 900). Otherwise a space ("mil e duzentos", "mil duzentos e trinta", "mil e um", "mil e cem", "dois milhões e cem") | convertToWords | `dr-a18` (grammar ABL, Tier 2); `lc-214-2025` art. 164 ("três milhões e seiscentos mil reais") and art. 484 ("três bilhões e oitocentos milhões de reais"); `lei-15321-2025` art. 2, § 1 ("duzentos e sete mil e trinta e sete reais") | consensus | cited |
| `currency.R12` | "de" after an exact scale: if the integer part ends in "milhão"/"milhões" or "bilhão"/"bilhões" (no smaller class after it), "de" goes before "reais" ("um milhão de reais"). With centavos the "de" stays ("um milhão de reais e cinquenta centavos"). With a smaller class after it, no "de" ("um milhão e quinhentos mil reais") | convertToWords | `dr-a18` (grammar ABL, Tier 2); `lei-15321-2025` art. 12 ("dez milhões de reais") and art. 3 ("cinco bilhões de reais"); `lc-214-2025` art. 82, alínea a ("um milhão de reais") | consensus | cited |
| `currency.R13` | "quatorze" is the default spelling for 14 in any class ("quatorze reais", "cento e quatorze reais", "mil e quatorze reais", "quatorze centavos"). With `fourteen: "catorze"` the spelling is "catorze" in the same places | convertToWords | `dr-a18` ("quatorze como padrão, oferecendo 'catorze' como opção configurável") | consensus | cited |
| `currency.R14` | A negative value is not accepted: `-` is not part of the shape (R1). `-12.30` raises `invalid_input` | convertToWords | Convention. Pending decision DEC-87 (open point 4) | convention | - |
| `currency.R15` | Zero (`0`, `0.00`) becomes "zero reais" | convertToWords | Convention. No source covers zero. Pending decision DEC-87 (open point 4) | convention | - |
| `currency.R16` | The integer part goes up to 999 bilhões, 999 milhões, 999 mil and 999 reais (below 1.000.000.000.000). An integer part equal to or above that raises `out_of_range`. Centavos do not count for the limit. There is no "trilhão" scale | convertToWords | Convention. No source sets a limit. Pending decision DEC-87 (open point 2) | convention | - |
| `currency.R17` | Form: all lower case; words separated by one space (U+0020); no comma, no hyphen, no space at the start or end. The form follows the cheque (`res-cmn-5071-2023` art. 10, § 1, I), without the comma that `lei-15321-2025` art. 2, § 1 puts between classes (open point 12) | convertToWords | Convention, referring to the cheque model | convention | - |
| `currency.R18` | No feminine inflection in money: "real" and "centavo" are masculine, and the numeral that counts reais stays masculine ("dois mil reais", "duzentos mil reais"). Feminine forms ("duas mil", "duzentas") belong to `number.convertToWords`, which is pending (open point 6) | convertToWords | Convention. `dr-a18` cites feminine inflection in general, not for money | convention | - |
| `currency.R19` | The integer part needs at least one digit: `.50` is invalid and `0.50` is valid. Leading zeros do not change the value: `0100.00` is `100.00` | format, convertToWords | C-NORM-2, C-NORM-4; convention | convention | - |
| `currency.R20` | `parse` takes the form that `format` writes (R3, R4): an optional `R$` followed by one space (U+0020), then the integer part, then a decimal comma and exactly two digits. `R$ 1.234,56`, `1.234,56`, `1234,56` and `0,50` are valid. Any other text raises `invalid_input` | parse | R3, R4; `lc-214-2025` art. 259 (printed form "R$ 100.000,00", with a space after `R$`); DEC-138 (the optional `R$` and a comma without dots) | convention | - |
| `currency.R21` | Thousands dots, when present, group the digits in threes (`1.234`, `12.345.678`). `1.23,45`, `1234.5,00` and `1.2345,00` are invalid. Leading zeros in the integer part are allowed (`0.100,00` is `100.00`) | parse | R4; DEC-138 | convention | - |
| `currency.R22` | `parse` returns a decimal string with two places and a point, with no thousands separator and no leading zero other than one `0` before the point: `1234.56`, `0.50`, `100.00`. One real is 100 centavos (R5) | parse | R5 (`lei-9069-1995` art. 1 §2); DEC-138 | convention | - |
| `currency.R23` | `parse` never rounds and never checks a limit: the digits it reads are the digits it returns. It takes no sign: `-R$ 1,00` is invalid. A value of more than 256 characters raises `invalid_input` (C-NORM-8) | parse | C-NORM-8; DEC-138 | convention | - |

### Algorithm of `convertToWords`

The steps run in order. Each step names the rule it applies.

1. **Options.** `fourteen` is `quatorze` or `catorze` (default `quatorze`). Another value, or another key, raises `invalid_argument` (R13, C-OPT-1, C-OPT-2).
2. **Length.** More than 256 characters raises `invalid_input` (C-NORM-8).
3. **Trim.** Remove the spaces at both ends (C-NORM-2). If nothing is left, `invalid_input` (R2).
4. **Shape.** The string must match `^[0-9]+(\.[0-9]{1,2})?$` (R1, R19). Otherwise `invalid_input` (R2).
5. **Parts.** `I` is the number before the point (leading zeros do not count). `C` are the centavos: the digits after the point, padded with a zero on the right to two places. Without a point, `C` = 0.
6. **Limit.** If `I` is 1.000.000.000.000 or more, `out_of_range` (R16).
7. **Zero.** If `I` = 0 and `C` = 0, the result is "zero reais" (R15). If `I` = 0, go to step 12.
8. **Classes.** Split `I` into three-digit classes: bilhão, milhão, mil and units. Keep only the classes whose value is above zero, from the largest to the smallest.
9. **Each class.** For each class of value `v` (1 to 999):
   a. `v` in words: 100 becomes "cem"; 101 to 199 becomes "cento" + " e " + the rest; 200 to 999 becomes the hundred and, if a rest is left, " e " + the rest; 1 to 99 becomes the ten and, if a unit is left, " e " + the unit. For 14 use `fourteen` (R9, R11, R13).
   b. Scale. Mil: `v` = 1 becomes "mil" (no "um"); otherwise "<v> mil". Milhão: `v` = 1 becomes "um milhão"; otherwise "<v> milhões". Bilhão: the same with "bilhão" and "bilhões". Units: no scale (R10).
10. **Joining.** Between two adjacent classes use " e " if the lower class is the last class and is below 100 or a round hundred (100, 200, … 900). Otherwise one space (R11).
11. **De.** If the last class is milhão or bilhão, add " de" (R12).
12. **Integer part and centavos.** If `I` > 0, add " " + "real" (if `I` = 1) or "reais". If `C` > 0, add " e " + `C` in words (1 to 99) + " centavo" (`C` = 1) or " centavos" (other values) (R6, R8). If `I` = 0, the result is only the centavos part.
13. **Final form.** Lower case, one word per space, no comma (R17).

Worked example with classes: `68529207037.00`. Classes: bilhão 68 ("sessenta e oito bilhões"), milhão 529 ("quinhentos e vinte e nove milhões"), mil 207 ("duzentos e sete mil"), units 37 ("trinta e sete"). Joining: bilhões to milhões, a space; milhões to mil, a space; mil to units, " e " (last class, 37 < 100). Result: "sessenta e oito bilhões quinhentos e vinte e nove milhões duzentos e sete mil e trinta e sete reais".

Worked example with "de": `1000000.50`. Class milhão 1 ("um milhão"), the last class is milhão, so " de"; "reais"; centavos 50 (" e cinquenta centavos"). Result: "um milhão de reais e cinquenta centavos".

## Edge cases

- `""` and `"   "`: `invalid_input` (R2). Convention.
- `"1234,56"` and `"1.234,56"`: `invalid_input` (R1). Convention.
- `"1234.5"`: counts as `1234.50` (R1). "mil duzentos e trinta e quatro reais e cinquenta centavos". Convention.
- `"1234.567"` and `"1234.560"`: `invalid_input` (R2). Convention, no rounding, even with a trailing zero.
- `".50"`: `invalid_input` (R19). `"5."`: `invalid_input` (R1).
- `"-12.30"`: `invalid_input` (R14). Pending decision DEC-87 (open point 4).
- `"0"` and `"0.00"`: "zero reais" (R15). Pending decision DEC-87 (open point 4).
- `"0.01"`: "um centavo" (R5, R8). The singular of centavo is printed in `lei-9069-1995`, without "de".
- `"0.50"`: "cinquenta centavos", with no reais part (R6). Convention: no source prints this form.
- `"1"` and `"1.00"`: "um real" (R8). The singular of real has no source read.
- `"100"`: "cem reais" (R7, R9).
- `"101"`: "cento e um reais" (R9).
- `"1000"`: "mil reais" (R10).
- `"1001"`: "mil e um reais" (R11). `"1100"`: "mil e cem reais" (R11).
- `"2000100"`: "dois milhões e cem reais" (R11).
- `"1000000"`: "um milhão de reais" (R12).
- `"1500000"`: "um milhão e quinhentos mil reais" (R11, R12).
- `"1000001"`: "um milhão e um reais" (R11). The plural comes from the integer value, not from the last class.
- `"1001000"`: "um milhão e mil reais" (R10, R11).
- `"1000230"`: "um milhão duzentos e trinta reais" (R11).
- `"1230200"`: "um milhão duzentos e trinta mil e duzentos reais" (R11). The "e" comes only before the last class.
- `"999999999999.99"`: the largest accepted value (R16). `"1000000000000"`: `out_of_range` (R16).
- `"١٢٣"` (Arabic-Indic digits): `invalid_input` (C-NORM-4).
- `"\u00A0100.00\u00A0"`: "cem reais" (C-NORM-2).
- Cheque: Res. CMN 5.071/2023, art. 3, lets a cheque omit the words for the centavos when it carries "e centavos acima". This function always writes the centavos when there are some. See open point 13.

## Examples

The full cases, with ids `currency.<function>.NNNN`, are in `contract.json`. This table shows every `convertToWords` and `format` case, in the same order, with its rule and source. The "Case" column gives only the id suffix.

| Case | Input | Function | Result | Rules | Case source kind | Source |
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
| 0072 | `R$ 1.234,56` | parse | `1234.56` | R20, R21, R22 | convention | Convention: R20 to R22 |
| 0073 | `1234,56` | parse | `1234.56` | R20, R22 | convention | Convention: R20 |
| 0074 | `0,50` | parse | `0.50` | R20, R22 | convention | Convention: R22 |
| 0075 | `R$100,00` | parse | error `invalid_input` | R20 | convention | Convention: R20 (no space after `R$`) |
| 0076 | `1234,5` | parse | error `invalid_input` | R20 | convention | Convention: R20 (two places) |
| 0077 | `1234.56` | parse | error `invalid_input` | R20 | convention | Convention: R20 (decimal comma only) |
| 0078 | `1.23,45` | parse | error `invalid_input` | R21 | convention | Convention: R21 |
| 0079 | `-R$ 1,00` | parse | error `invalid_input` | R23 | convention | Convention: R23 |

Case source kinds (C-PROV-3): `official` is printed in a Tier 1 text (the words are the Portuguese printed text). `secondary` comes from a Tier 2 source, or from a printed example in a law we did not read in full. `derived` was computed by our check script from the rule cited. `convention` follows the convention cited. No case is `model`.

Punctuation difference: Lei 15.321/2025 prints a comma between classes (case 0048 of `convertToWords`). The cases here have no comma (R17). The words are the same.

## Open points

1. **Input type. Closed.** The input is a decimal string, type `decimal` of contract-format §5. Integer centavos (`123456`) are dropped.
2. **Maximum value (`out_of_range`). Pending decision DEC-87.** No source sets a limit. Recommendation: integer part below 1.000.000.000.000 (R16). Alternatives: add the "trilhão" scale (10^12, which does not appear in any source read), or a smaller limit. Open: which limit?
3. **Singular (R8).** "um centavo" is printed in `lei-9069-1995` art. 25, § 2, with "de REAL". We use "um centavo", as the cheque model does (no "de" on the unit). "um real" has no source read. Open: which citable grammar gives "um real"? And confirm that the "de" of the law is left out.
4. **Negative and zero (R14, R15). Pending decision DEC-87.** Recommendation: `-12.30` raises `invalid_input`; zero becomes "zero reais". Alternative for zero: `invalid_input`, since a cheque has no zero amount. Open: confirm both rules. For `format`, the earlier proposal (`-R$ 12,30`) stays open, separately.
5. **Thousands and space (R4).** Open point of the `format` function, unchanged. `lc-214-2025` prints "R$ 1.000.000,00", which confirms the thousands dot. The type of space stays open.
6. **Feminine inflection (R18).** It does not apply to money: reais and centavos are masculine. Open: confirm that inflection stays out of `currency`. The feminine forms of the numerals are in `number.convertToWords` (option `gender`, DEC-137).
7. **Option `fourteen` (R13).** Proposed name `fourteen`, values `quatorze` (default) and `catorze`. Open: confirm the name. `catorze` is printed in `bcb-manual-dict` ("catorze dias"), not in a money amount.
8. **Grammar source (R9 to R13).** `dr-a18` cites "ABL / Gramática normativa" with no title and no page. The printed examples in acts (`lc-214-2025`, `lei-15321-2025`, `res-cmn-5071-2023`) confirm the forms, but do not state the rules. R9 to R13 stay `consensus` with status `cited` until there is an exact citation.
9. **Texts read in this review.** Lei 9.069/1995 art. 1, §§ 1, 2 and 5, and art. 25, § 2; Lei 7.357/1985 art. 12; Resolução CMN 5.071/2023 art. 2, V, art. 3, art. 6, art. 10, § 1, I, and art. 18; Decreto 12.002/2024 art. 11, item 2.3; LC 214/2025 and Lei 15.321/2025 (printed examples only). None states the algorithm. Lei 7.357 art. 12 only says that the words prevail in a conflict with the figures.
10. **Decimal places above two (R2). Pending decision DEC-87.** Recommendation: `invalid_input`, no rounding. Lei 9.069/1995 art. 1, § 5, lets fractions below the centavo be dropped only in securities markets, exchange rates, UFIR and specific calculations, "ao final dos cálculos" (at the end of the calculations). That is not a rule for writing an amount. Open: confirm.
11. **`currency.parse` (DEC-138).** The output is a decimal string with two places (`1234.50`, R22). The input is the display form of `format` (R20), with the `R$` prefix optional and the thousands dots optional. Open: confirm that `R$1.234,56` (no space) stays invalid, and that the bare `1234,56` form is accepted.
12. **Comma between classes (R17). Convention.** Lei 15.321/2025 art. 2, § 1, writes "sessenta e oito bilhões, quinhentos e vinte e nove milhões, duzentos e sete mil e trinta e sete reais". Our form has no comma. The words are the same. Open: confirm the form without a comma.
13. **Cheque exemption for centavos. Note, no decision.** Res. CMN 5.071/2023, art. 3, lets a cheque leave out the words for the centavos when it carries "e centavos acima" or the full amount in figures. That rule belongs to the cheque form. This function writes the centavos when there are some. Whoever fills in the cheque decides.
