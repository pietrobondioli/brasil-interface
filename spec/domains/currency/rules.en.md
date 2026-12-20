# Currency (`currency`)

> Catalog (generated, do not edit): family `words-and-text` · `currency.convertToWords` (pending), `currency.format` (consensus, cited), `currency.parse` (pending)
>
> PT-BR is normative (C-DOC-1). Both files carry the same rule ids.

## What it is

Brazilian real amounts as text. There are two forms: the display form (`R$ 1.234,56`) and the amount in words (`mil duzentos e trinta e quatro reais e cinquenta e seis centavos`), used on cheques and in contract text. Lei 9.069/1995 defines the real and the centavo. No act defines the words algorithm. The grammar comes from a consensus source (Tier 2). The display form comes from the cheque model in Resolução CMN 5.071/2023, as `dr-a18` cites it.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `lei-9069-1995` | Lei 9.069/1995 | 1 | art. 1 §2 (centavo = 1/100 of the real) | read | Defines the real and the centavo. Does not define words. The symbol `R$` appears only in the text of `dr-a18`, not in the law we read |
| `lei-7357-1985` | Lei 7.357/1985 (Cheque Law) | 1 | art. 12 | cited | Cited in `dr-a18`. Text: "Feita a indicação da quantia em algarismos e por extenso, prevalece esta no caso de divergência." (When the amount is written in figures and in words, the words prevail in case of conflict.) Does not define grammar |
| `res-cmn-5071-2023` | Resolução CMN 5.071, of 26/04/2023 | 1 | cheque standard model and CCF (via `dr-a18`) | cited | Examples: `R$ 100,00 (cem reais)` and `R$ 3,41 (três reais e quarenta e um centavos)`. Not read by us |
| `dr-a18` | Secondary research compilation (Dec 2026), section A18 (amounts in words) | 2 | Section A18 | read | Source of the grammar rules (ABL, Tier 2) and of the citations above. Names no grammar book or page |
| `decreto-12002-2024` | Decreto 12.002/2024 | 1 | via `dr-a18` | cited | Requires the amount in figures with the words in brackets, in federal normative acts. Does not change this function's algorithm |

What the sources do **not** settle: none states the words algorithm, the singular form, or the treatment of zero, negative amounts or a maximum. Those parts are convention or open points.

Wrong citations: none for this function. Do not use Lei 9.069/1995 as a source for words rules. It defines only the real and the centavo.

## Functions

| Id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `currency.format` | format | `(value: string, options?) -> string` | none | `invalid_input` |
| `currency.convertToWords` | convert · **pending** | `(value: string, options?) -> string` | `fourteen: "quatorze" \| "catorze" = "quatorze"` (proposed name, open point 7) | `invalid_input`, `out_of_range` (limit to be set, open point 2), `invalid_argument` (option with a wrong value) |
| `currency.parse` | parse · **pending** | `(value: string) -> string` | none | not specified yet (no behaviour doc) |

## Normalisation

- **The input is text**, never a floating-point number (rule R1).
- C-NORM-2 (trim, includes U+00A0) and C-NORM-4 (ASCII digits `0`-`9` only) apply.
- No input separator. `.` is the decimal point. Comma as decimal mark and thousands dots are not accepted in input (R1, R2).
- Display form: `R$ ` + integer with `.` every three digits + `,` + always two digits (R3, R4).
- Words form: lower case, no leading zeros, no initial capital.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `currency.R1` | The input is a decimal string: ASCII digits, an optional point, and one or two digits after it (`1234`, `1234.5`, `1234.56`). Decimal comma, thousands dots and other characters are invalid | format, convertToWords | C-NORM-2, C-NORM-4; input type: open point 1 | convention | - |
| `currency.R2` | An empty input, a wrong shape or more than two decimal places raises `invalid_input`. Nothing is rounded | format, convertToWords | C-ERR-1 (`invalid_input`); open point 10 | convention | - |
| `currency.R3` | `format` writes `R$ ` followed by the value with a decimal comma and two digits: `100` becomes `R$ 100,00`; `3.41` becomes `R$ 3,41` | format | `res-cmn-5071-2023` (examples), via `dr-a18` | consensus | cited |
| `currency.R4` | Thousands grouped by `.` every three digits (`1.234,56`). One space (U+0020) between `R$` and the number | format | Convention. The example in `dr-a18` shows no thousands. Open point 5 | convention | - |
| `currency.R5` | One real has 100 centavos. The centavo is one hundredth of the real | convertToWords | `lei-9069-1995` art. 1 §2 | official | read |
| `currency.R6` | `convertToWords` writes the integer part in words, followed by "real" (value 1) or "reais" (other values). If there are centavos, it adds "e" and the centavos in words with "centavo" (1) or "centavos" (other values) | convertToWords | `res-cmn-5071-2023` (example "três reais e quarenta e um centavos"); `lei-7357-1985` art. 12 | consensus | cited |
| `currency.R7` | With no centavos there is no centavos part: `100` becomes "cem reais" | convertToWords | `res-cmn-5071-2023` (example "R$ 100,00 (cem reais)") | consensus | cited |
| `currency.R8` | Singular: "um real" and "um centavo". `dr-a18` does not give the singular form | convertToWords | No source read. Open point 3 | convention | unconfirmed |
| `currency.R9` | "cem" for exactly 100 inside a group. "cento" before a ten or a unit ("cento e um") | convertToWords | `dr-a18` (grammar, ABL, Tier 2) | consensus | cited |
| `currency.R10` | No "um" before "mil" ("mil e quinhentos reais") | convertToWords | `dr-a18` | consensus | cited |
| `currency.R11` | "e" inside each three-digit group ("duzentos e trinta"). Between groups, "e" comes only before the last group, when that group is under 100 or a round hundred ("mil e duzentos"). Otherwise no "e" ("mil duzentos e trinta") | convertToWords | `dr-a18` | consensus | cited |
| `currency.R12` | "de" after an exact scale (milhão, bilhão) when nothing follows: "um milhão de reais". With something after it, no "de": "um milhão e quinhentos mil reais" | convertToWords | `dr-a18` | consensus | cited |
| `currency.R13` | "quatorze" is the default spelling. With `fourteen: "catorze"`, the spelling is "catorze" | convertToWords | `dr-a18` ("quatorze como padrão, oferecendo 'catorze' como opção configurável") | consensus | cited |

Rule count: R1 to R13. Feminine inflection is not a rule of this function (open point 6).

## Edge cases

- `""` and `"   "`: `invalid_input` (R2). Convention.
- `"1234,56"` and `"1.234,56"`: `invalid_input` (R1). Convention. Open point 1.
- `"1234.5"`: counts as `1234.50` (R1). Convention.
- `"1234.567"`: `invalid_input` (R2). Convention, no rounding.
- `"-12.30"`: no rule. Open point 4.
- `"١٢٣.٠٠"` (Arabic-Indic digits): `invalid_input` (C-NORM-4).
- `"0"` and `"0.00"`: no rule. Open point 4.
- `"0.01"`: "um centavo" (R6, R8). The singular has no source.
- `"0.50"`: "cinquenta centavos", with no reais part. Convention: no source gives this form.
- `"100"`: "cem reais" (R7, R9).
- `"101"`: "cento e um reais" (R9).
- `"1000"`: "mil reais" (R10).
- `"1000000"`: "um milhão de reais" (R12).
- `"1500000"`: "um milhão e quinhentos mil reais" (R11, R12).
- `"1000230"`: "um milhão duzentos e trinta reais" (R11).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `100` | format | `R$ 100,00` | R3 | secondary | `dr-a18` (cheque model) |
| `3.41` | format | `R$ 3,41` | R3 | secondary | `dr-a18` (cheque model) |
| `1234.56` | format | `R$ 1.234,56` | R3, R4 | derived | Mask. The thousands are convention (R4). Checked with a script |
| `100` | convertToWords | `cem reais` | R6, R7, R9 | secondary | `dr-a18` ("R$ 100,00 (cem reais)") |
| `3.41` | convertToWords | `três reais e quarenta e um centavos` | R6 | secondary | `dr-a18` (cheque model) |
| `101` | convertToWords | `cento e um reais` | R9 | derived | Rule R9. Checked with a script |
| `1500` | convertToWords | `mil e quinhentos reais` | R10, R11 | secondary | `dr-a18` ("mil e quinhentos") |
| `1200` | convertToWords | `mil e duzentos reais` | R11 | secondary | `dr-a18` ("mil e duzentos") |
| `1230` | convertToWords | `mil duzentos e trinta reais` | R11 | secondary | `dr-a18` ("mil duzentos e trinta") |
| `1000000` | convertToWords | `um milhão de reais` | R12 | secondary | `dr-a18` ("um milhão de reais") |
| `1500000` | convertToWords | `um milhão e quinhentos mil reais` | R11, R12 | secondary | `dr-a18` ("um milhão e quinhentos mil reais") |
| `1000230` | convertToWords | `um milhão duzentos e trinta reais` | R11 | derived | Rule R11. Checked with a script |
| `1234.56` | convertToWords | `mil duzentos e trinta e quatro reais e cinquenta e seis centavos` | R6, R11 | derived | Checked with a script |
| `0.50` | convertToWords | `cinquenta centavos` | R6 | convention | No reais part. No source gives this form |
| `0.01` | convertToWords | `um centavo` | R6, R8 | convention | Singular has no source (R8) |

The `secondary` cases come from the secondary compilation (`dr-a18`), which is Tier 2. The source text (Resolução CMN 5.071) was not read. The `derived` cases were computed by our check script, which follows the rules above. None is `official`.

## Open points
1. **Input type.** The text uses a decimal string (`"1234.56"`). The alternative is integer centavos (`123456`). A decimal string avoids floating point and keeps the form readable. No source decides. Open: keep the decimal string, or use integer centavos? If this changes, R1 and the examples change.
2. **Maximum value (`out_of_range`).** No source sets a limit. C-ERR-1 uses `10**18` as an example, but that example is for `number.convertToWords`, not a limit of this function. Open: what is the limit?
3. **Singular (R8).** "um real" and "um centavo" have no source read. Open: which citable grammar gives the singular? Before the provenance can rise, we need one.
4. **Negative and zero.** No source. Proposal: `format` of `-12.30` becomes `-R$ 12,30`. `convertToWords` refuses a sign with `invalid_input`. Zero: "zero reais", or an error. Open: decide the sign and zero rules.
5. **Thousands and space (R4).** The example in `dr-a18` shows `R$ 100,00` and no thousands. The thousands dot and the plain space are convention. Alternative: a no-break space (U+00A0), so a line does not break between `R$` and the number. Open: which space should be used?
6. **Feminine inflection.** `dr-a18` cites feminine inflection as a general rule ("duas mil, duzentas"). For money it changes nothing: reais and centavos are masculine. So it is not an option of `currency`. The rule belongs to `number.convertToWords`, which has no doc yet. Open: confirm that inflection stays out of `currency`.
7. **Catorze option.** The source exists (`dr-a18`). The option name (`fourteen`) is a proposal. Open: confirm the option name.
8. **Grammar source.** `dr-a18` cites "ABL / Gramática normativa" with no title and no page. R9 to R13 stay `consensus` with status `cited` until there is an exact citation.
9. **Texts not read.** Only Lei 9.069 art. 1 §2 was checked against its text. Lei 7.357 art. 12, Resolução CMN 5.071/2023 and Decreto 12.002/2024 come only from `dr-a18`. The `R$` symbol too.
10. **Decimal places above two (R2).** Proposal: `invalid_input`, no rounding. Open: confirm this rule?
11. **`currency.parse`.** No behaviour doc yet. Open: should its canonical output form be decided together with point 1?
