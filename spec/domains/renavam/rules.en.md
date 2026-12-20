# RENAVAM (`renavam`)

> Provenance: **consensus** · Source status: **cited** · Family: `check-digit-documents` · Catalog: `renavam.isValid`, `renavam.generate` · Status: ship (DEC-60)
>
> PT-BR is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.

## What it is

The RENAVAM code is the vehicle registry number of the RENAVAM system. The secondary compilation (`dr-a9`) says Portaria DENATRAN 27/2013 consolidates it as an 11-digit code: 10 base digits and 1 check digit. Older historical codes have 9 digits. The Portaria gives the check digit only as "peso 9". The weights and the remainder rule below are consensus (DEC-60).

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `portaria-denatran-27-2013` | Portaria DENATRAN 27/2013 (RENAVAM) | 1 | Article not captured; "peso 9" (per `dr-a9`) | cited | Partial read. Says only "peso 9" for the check digit. The 11-digit length and the 9-digit padding come from the compilation's reading (`dr-a9`). Not confirmed by us |
| `dr-a9` | Secondary research compilation (Dec 2026), section A9 (RENAVAM) | 2 | section A9 | read | Weights, `r = (s × 10) mod 11`, the 9-digit padding, five examples (no traceable source; two labelled "vetor de ouro") |

What the sources do **not** settle: the Portaria text for the weights (it says only "peso 9"), any display mask, and any rule for the all-zero number. No source gives a mask. No source rejects the all-zero number.

Wrong citations: none found for RENAVAM.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `renavam.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |
| `renavam.generate` | generate | `(options?) -> string` | none (catalog lists none) | none |

The catalog has no `renavam.format` or `renavam.parse`.

## Normalisation

- C-NORM-1 to C-NORM-4, C-NORM-7 (through R3 and R4) and C-NORM-8 apply.
- Separators (C-NORM-3): ASCII space only. No source gives a display mask, so `.` and `-` are invalid (Open points).
- Alphabet: ASCII digits `0`-`9` only.
- Lengths: 11 digits, or 9 digits for a historical code that is padded by R3. Any other length is invalid.
- Canonical form: 11 digits, `63977791104`. A 9-digit input is padded to 11 before any check.
- Display mask: none in the sources.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `renavam.R1` | The canonical form has 11 ASCII digits: 10 base digits and 1 check digit (position 11) | isValid, generate | `portaria-denatran-27-2013` (11 digits, via `dr-a9`); C-NORM-6 | official | cited |
| `renavam.R2` | Separators: ASCII space only. Any other character makes the value invalid | all | C-NORM-3 | convention | n/a |
| `renavam.R3` | A 9-digit value is a historical code. Pad it with two zeros on the left to 11 digits (`00` + the 9 digits). Apply R5 to R7 to the padded value. No other padding exists | isValid | `portaria-denatran-27-2013` via `dr-a9` ("preenchidos com dois zeros à esquerda"); C-NORM-7 | official | cited |
| `renavam.R4` | Any other length (10 digits, or more than 11) makes the value invalid | isValid | C-NORM-7 | convention | n/a |
| `renavam.R5` | s = Σ dᵢ × wᵢ over digits 1 to 10, with weights w = 3, 2, 9, 8, 7, 6, 5, 4, 3, 2. Digit 11 is not in the sum | isValid, generate | `dr-a9`; `portaria-denatran-27-2013` says only "peso 9" | consensus | cited |
| `renavam.R6` | r = (s × 10) mod 11. DV = 0 if r = 10. Otherwise DV = r. The full map is in the table below | isValid, generate | `dr-a9` | consensus | cited |
| `renavam.R7` | Digit 11 must equal DV from R6. Otherwise the value is invalid | isValid | `dr-a9` | consensus | cited |
| `renavam.R8` | generate returns a value that passes R1 and R5 to R7. The 10 base digits are uniform random. Test data only (C-SIG-5) | generate | C-SIG-5 | convention | n/a |

Remainder map for R6, written in full. Row m is s mod 11. Row r is (s × 10) mod 11, which is the same as (11 − m) mod 11:

| m = s mod 11 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| r = (s × 10) mod 11 | 0 | 10 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 |
| DV | 0 | 0 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 |

So DV = 11 − m, with 10 and 11 mapped to 0. The map is the same as the PIS map (`pis.R4`).

Worked example (`63977791104`):

- Digits 1 to 10: 6, 3, 9, 7, 7, 7, 9, 1, 1, 0. Products: 18, 6, 81, 56, 49, 42, 45, 4, 3, 0.
- s = 304. m = 304 mod 11 = 7. r = (3040) mod 11 = 4. DV = 4.
- Digit 11 is 4: valid.

Worked example with a 9-digit input (`123456789`, derived):

- Padded: `00123456789`. Digits 1 to 10: 0, 0, 1, 2, 3, 4, 5, 6, 7, 8. s = 156. m = 2, r = 9, DV = 9.
- Digit 11 is 9: valid.

## Edge cases

- `""` and `"   "`: `isValid` false (R4). Convention.
- `"63977791104"`, `" 6397 7791 104 "`: both normalise to `63977791104` and are valid (R2). Convention.
- `"6397-7791104"`, `"6397.7791104"`: `-` and `.` are not RENAVAM separators, so invalid (R2). Convention (Open points).
- `"6397779110"` (10 digits): invalid (R4). Convention.
- `"639777911"` (9 digits): padded to `00639777911`, DV 0, digit 11 is 1: invalid (R3, R7).
- `"123456789"` (9 digits): padded to `00123456789`, DV 9, valid (R3).
- `"00639884962"`: valid. Leading zeros count (C-NORM-1).
- `r = 0` branch: `"12345678900"` (s = 231, m = 0). `r = 10` branch: `"00000000060"` (s = 12, m = 1, r = 10 maps to DV 0).
- Letters or Unicode digits: invalid (R2, C-NORM-4).
- `"00000000000"`: passes R5 to R7 and `isValid` returns true. No source rejects it (Open points).
- All-same strings `11111111111` to `99999999999`: only `00000000000` passes. For d = 1 to 9 the string `ddddddddddd` has DV = 6, 1, 7, 2, 8, 3, 9, 4, 0 (s = 49d), but its 11th digit is d, so it fails R7.
- A value longer than 256 characters: `isValid` false without further work (C-NORM-8).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `63977791104` | isValid | true | R1, R5-R7 | secondary | `dr-a9` example (s = 304, r = 4) |
| `72176426415` | isValid | true | R1, R5-R7 | secondary | `dr-a9` example (s = 204, r = 5) |
| `00639884962` | isValid | true | R5-R7 | secondary | `dr-a9` example (s = 284, r = 2) |
| `12345678900` | isValid | true | R6 (r = 0) | secondary | `dr-a9` example (s = 231) |
| `00012345679` | isValid | true | R6 (r = 9) | secondary | `dr-a9` example (s = 112, r = 9) |
| `00000000060` | isValid | true | R6 (r = 10, DV 0) | derived | s = 12, m = 1 |
| `123456789` | isValid | true | R3 (padded to `00123456789`) | derived | s = 156, r = 9 |
| `639777911` | isValid | false | R3, R7 | derived | padded `00639777911`, s = 275, DV 0, digit 11 is 1 |
| `6397779110` | isValid | false | R4 | convention | C-NORM-7 |
| `63977791105` | isValid | false | R7 | derived | DV must be 4 |
| `11111111111` | isValid | false | R7 | derived | DV would be 6 |
| `00000000000` | isValid | true | R5-R7 | derived | s = 0, DV 0; no rule rejects it (Open points) |
| none | generate | 11 digits, `isValid` true | R8 | model | property (oracle) |

Round-trip property (C-SIG-3 does not apply: there is no `parse` or `format`). For every draw, `isValid(generate()) == true`.

## Open points

1. **Padding (R3).** The 9-digit rule comes from the compilation's reading of Portaria 27/2013 (`dr-a9`: "devendo códigos históricos de 9 dígitos ser preenchidos com dois zeros à esquerda"). The Portaria is a partial read, and we have not read this sentence. `isValid` follows the compilation and accepts 9 digits after padding. If the Portaria text says otherwise, R3 and the 9-digit rows change. Open: does the Portaria text confirm the 9-digit padding in R3?
2. **Weights and remainder.** The Portaria says only "peso 9". The weights (R5) and the remainder rule (R6) are consensus (`dr-a9`). The function label stays `consensus` until the Portaria or another Tier 1 text gives them.
3. **All-zero number.** `00000000000` passes R5 to R7. It is the only all-same string that passes. No source rejects it. The same question applies to PIS (DEC-62, `pis.R6`). Open: reject it as a convention, or accept it as valid (current behaviour)?
4. **Separators.** ASCII space only, under C-NORM-3, because no source gives a display mask. `-` and `.` are invalid. Open: keep this, or name the separators to accept?
5. **`generate` options.** The catalog lists none. No display mask exists in the sources, so no `formatted` option is added here. Open: should `renavam.generate` take a `formatted` option once a display mask is sourced?
6. **Unsourced vectors.** The five examples in `dr-a9` have no traceable source. Two are labelled "vetor de ouro" with no source. They are kept as `secondary` only.
