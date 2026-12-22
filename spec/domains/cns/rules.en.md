# National Health Card (`cns`)

> Catalog (generated, do not edit): family `check-digit-documents` · `cns.format` (consensus, cited, no contract yet), `cns.isValid` (consensus, cited, no contract yet), `cns.parse` (consensus, cited, no contract yet)

> The PT-BR text is normative (C-DOC-1). This text must carry the same rule ids as `rules.pt-br.md`.

## What it is

The CNS (Cartão Nacional de Saúde, also called Cartão SUS) is the single identification number of SUS users. The Ministry of Health generates the number and it is valid across the whole country (Portaria GM/MS 940/2011, arts. 2 and 15). The number has 15 digits and two types. The **definitive** type starts with 1 or 2 and has a check digit. The **provisional** type starts with 7, 8 or 9 and was issued without a link to PIS. The ordinance does not give the check-digit algorithm. So the rules in this document are consensus (Tier 2).

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `portaria-gm-ms-940-2011` | Portaria GM/MS 940, of 28/04/2011 (Sistema Cartão Nacional de Saúde) | 1 | arts. 2, 8 and 15; Annex (card specifications) | read | Read from the archived text. It says the number is unique and issued by the Ministry of Health. It does not say the length (15 digits) or the check-digit algorithm |
| `dr-a7` | Secondary research compilation (Dec 2026), section A7 (CNS) | 2 | Section A7 | cited | Gives both types, the formulas and six examples. It cites the ordinance, but the ordinance text does not reproduce the algorithm. Checked for internal consistency, not as an authority |

What the sources **do not** settle: the 15-digit length, the definitive formula and the provisional formula come only from `dr-a7`. No Tier 1 text we read confirms them. So the provenance is `consensus` and the status is `cited`. The `official` label needs a Ministry of Health text that gives the algorithm.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `cns.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |
| `cns.format` | format | `(value: string) -> string` | none | `invalid_input` |
| `cns.parse` | parse | `(value: string) -> string` | none | `invalid_input` |

## Normalisation

- C-NORM-1, C-NORM-2, C-NORM-4 and C-NORM-7 apply. C-NORM-5 does not (digits only).
- Separators (C-NORM-3): only the ASCII space, at any position. The sources define no mask with other separators. A dot, a hyphen or a slash is an invalid character.
- Alphabet: ASCII digits `0`-`9` only.
- Length: exactly 15 after normalisation. No padding.
- Canonical form: 15 digits, `123456789010000`.
- Display mask: none in the sources (DEC-105). `format` returns the canonical form.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `cns.R1` | After normalisation, the value has 15 ASCII digits | all | `dr-a7` (A7, "15 dígitos"); C-NORM-7 | consensus | cited |
| `cns.R2` | Only the ASCII space is a separator. Any other character makes the value invalid | all | C-NORM-3, C-NORM-4 | convention | n/a |
| `cns.R3` | The first digit gives the type: 1 or 2 is definitive (R4 to R6); 7, 8 or 9 is provisional (R7). Another first digit has no type in the sources: `isValid` returns `false` until DEC-104 is decided | isValid | `dr-a7` (A7, types) | consensus | cited |
| `cns.R4` | Definitive, step 1: s = sum of d(p) × (16 − p) for p = 1 to 11, where d(p) is the digit at position p (weights 15 to 5). r = s mod 11. If r = 0, dv = 0. If r = 2 to 10, dv = 11 − r. If r = 1, R5 applies | isValid | `dr-a7` (A7, definitive) | consensus | cited |
| `cns.R5` | Definitive, case r = 1 (dv would be 10): s2 = s + 2. Positions 12 to 14 are `001` and position 15 is dv2 = 11 − (s2 mod 11). Since s ≡ 1 (mod 11), s2 mod 11 = 3, so dv2 = 8 always. The number is pis11 + `001` + `8` | isValid | `dr-a7` (A7, dv = 10 case); derived calculation | consensus | cited |
| `cns.R6` | Definitive, other cases (r = 0 or r = 2 to 10): positions 12 to 14 are `000` and position 15 is the dv of R4 | isValid | `dr-a7` (A7, definitive) | consensus | cited |
| `cns.R7` | Provisional (first digit 7, 8 or 9): valid when the sum of d(p) × (16 − p) for p = 1 to 15 is divisible by 11. There is no separate check digit | isValid | `dr-a7` (A7, provisional) | consensus | cited |
| `cns.R8` | `format` returns the 15 canonical digits when R1 and R2 hold. It does not check R3 to R7 (C-SIG-2) | format | C-SIG-2; DEC-105 | convention | n/a |
| `cns.R9` | `parse` returns the canonical form when R1 and R2 hold. It does not check R3 to R7 (C-SIG-2) | parse | C-NORM-6, C-SIG-2 | convention | n/a |

Remainder table for R4 (pis11 is the definitive part without its check digit):

| r = s mod 11 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| dv | 0 | R5 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 |

Worked examples (from `dr-a7`, rechecked here):

- R4, plain (`123456789010000`): pis11 = `12345678901`. s = 1·15 + 2·14 + 3·13 + 4·12 + 5·11 + 6·10 + 7·9 + 8·8 + 9·7 + 0·6 + 1·5 = 440. r = 0, dv = 0. Result: `12345678901` + `000` + `0`.
- R4, plain (`200055910360003`): pis11 = `20005591036`. s = 272. r = 8, dv = 3.
- R5 (`100000000060018`): pis11 = `10000000006`. s = 45. r = 1, so s2 = 47, 47 mod 11 = 3, dv2 = 8. Result: `10000000006` + `001` + `8`. Check: the weighted sum of the 15 digits (weights 15 to 1) is 45 + 2 + 8 = 55, divisible by 11.
- R7 (`700000000000005`): weighted sum = 7·15 + 5·1 = 110, divisible by 11.
- R7 (`898001161218361`): sum = 495, divisible by 11.
- R7 (`900012345678906`): sum = 396, divisible by 11.

## Edge cases

- `""` and `"   "`: `isValid` false; `format` and `parse` give `invalid_input` (R1). Convention.
- `"123 456 789 010 000"`: valid. The space is a separator (R2). Same as `123456789010000`.
- `"123.456.789-010000"`: invalid. A dot and a hyphen are not CNS separators (R2). Convention, C-NORM-3.
- `"12345678901000"` (14 digits) and `"1234567890100000"` (16 digits): invalid (R1). No padding, no truncation.
- `"１２３４５６７８９０１００００"` (full-width digits): invalid (C-NORM-4).
- `"123456789010001"`: wrong check digit (it should be 0). `isValid` false (R6). `format` still returns `123456789010001` (R8).
- `"100000000060010"`: case r = 1, but positions 12 to 15 should be `0018`. `isValid` false (R5).
- `"111111111111111"`: pis11 = `11111111111` has r = 0, so the dv is 0 and the right number is `111111111110000`. `isValid` false (R6).
- `"700000000000006"`: weighted sum with weights 15 to 1 = 7·15 + 6·1 = 111, remainder 1 when divided by 11. `isValid` false (R7).
- `"000000000000000"`: first digit 0. No type in the sources: `isValid` false under the DEC-104 recommendation, even if the sum were divisible by 11.
- A value of more than 256 characters: `isValid` false without further work (C-NORM-8).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `123456789010000` | isValid | true | R1, R2, R4, R6 | secondary | `dr-a7` (A7, plain, dv = 0) |
| `200055910360003` | isValid | true | R4, R6 | secondary | `dr-a7` (A7, s = 272, dv = 3) |
| `100000000060018` | isValid | true | R3, R5 | secondary | `dr-a7` (A7, dv = 10 case) |
| `700000000000005` | isValid | true | R7 | secondary | `dr-a7` (A7, provisional) |
| `898001161218361` | isValid | true | R7 | secondary | `dr-a7` (A7, provisional) |
| `900012345678906` | isValid | true | R7 | secondary | `dr-a7` (A7, provisional) |
| `123456789010001` | isValid | false | R6 | derived | the dv should be 0 |
| `100000000060010` | isValid | false | R5 | derived | positions 12 to 15 should be `0018` |
| `123456789010001` | format | `123456789010001` | R8 | derived | form only, check digit not checked |
| `1234567890100` | parse | `invalid_input` | R1 | convention | C-NORM-7 |
| `123 456 789 010 000` | parse | `123456789010000` | R2, R9 | convention | C-NORM-3 |

Round-trip properties (C-SIG-3): for every `x` where `parse(x)` succeeds, `parse(format(x)) == parse(x)` and `isValid(format(x)) == isValid(x)`.

## Open points

1. **Tier 1 text.** No Ministry of Health text we read gives the algorithm, the 15-digit length or the two types. Until one is read, the function is `consensus` and cannot be labelled `official`. Next step: find and archive a DATASUS technical note or the Portaria de Consolidação that gives the algorithm.
2. **First digit outside 1, 2, 7, 8 and 9** (DEC-104). No source defines a type for them. The recommendation is `isValid` false.
3. **Display mask** (DEC-105). Cards show the number with spaces, but no source we read defines a mask. For now `format` returns the 15 digits.
4. **Link to PIS** in the definitive type. The source says the number derives from PIS/PASEP but does not say how. `isValid` does not check that the first 11 digits are a valid PIS. The PIS algorithm belongs to the `pis` domain.
5. **Examples from `dr-a7`.** The compilation itself says most test vectors have no traceable document. The examples above were recalculated here. Only the six checked cases are `secondary`.
