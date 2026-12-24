# State registration (`ie`)

> Catalog (generated, do not edit): family `ie` · `ie.format` (consensus, read), `ie.generate` (consensus, read), `ie.isValid` (consensus, read), `ie.parse` (consensus, read)
>
> PT-BR is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.
>
> Scope of this document: São Paulo (SP) only. The other 26 UFs are pending (see Open points).

## What it is

The state registration (inscrição estadual, IE) is the ICMS taxpayer register number. Each state tax authority (Fisco estadual) issues its own, with its own format, length, mask and check-digit rule. SP uses two forms: the commercial and industrial form (12 digits, two check digits at positions 9 and 12) and the rural producer form (`P` followed by 12 digits, one check digit at position 10 when the `P` counts as position 1).

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `sintegra-roteiros-2023` | SINTEGRA roteiro de crítica da inscrição estadual de SP, printout of the portal (2023-09-13) | 2 (consensus, DEC-59) | SP, item I (format, steps a and b, example) and item II (format, calculation, example) | read | Prints `110.042.490.114` and `P-01100424.3/002`. Two printing errors: step b of item I says `(118)`, but the sum is 125; the last line of item II reads `P-011000424.3/002`, with one extra zero. It is not an act: the roteiro does not say where the rule comes from. |
| `dr-partb` | Secondary research compilation (Dec 2026), Part B (27 UFs) | 2 | Master table, SP row; "Resolução das Disputas Prioritárias", SP passage | read | Repeats the SP rules. Calls SP Tier 1 (SEFAZ-SP/CADESP), but cites no act. DEC-59 grades SP as consensus, and this document follows DEC-59. |
| `ie-comparison` | IE rule comparison (spike), sections 2 to 4 | 2 | Section 2, SP row; section 4, SP rural | read | Confirms both check digits and the rural example. Shows that Portaria CAT 17/2003 (example `P-0462.0001.5/000`) is revoked and does not match the current rule. |

What the sources **do not** settle: no SEFAZ-SP act has been read. CAT 141/2010 and CAT 153/2011 are cited but not read (`ie-comparison`, section 6, item 7). So the SP rule is `consensus`, not `official` (C-PROV-1, DEC-59).

Wrong citations, do not re-add: the rural example of Portaria CAT 17/2003 (`P-0462.0001.5/000`). Under the current rule it gives DV 1, not 5. Also do not use step b of item I with the value 118.

## Functions

| Id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `ie.isValid` | predicate | `(value: string, uf: uf, options?) -> bool` | `mode: permissive \| strict`, default `permissive` (R8) | `invalid_argument` and `unsupported` for the UF (R1); none for the value (returns `false`) |
| `ie.format` | format | `(value: string, uf: uf) -> string` | none | `invalid_input` (shape); `invalid_argument` and `unsupported` for the UF (R1) |
| `ie.parse` | parse | `(value: string, uf: uf) -> string` | none | `invalid_input` (shape); `invalid_argument` and `unsupported` for the UF (R1) |
| `ie.generate` | generate | `(options?) -> string` | `formatted: bool = false` | `invalid_argument` (bad UF or option); `unsupported` (UF other than SP, R1, R10) |

`uf` is a required argument (C-SIG-9): without the UF the registration has no meaning. `format` and `parse` take no options, because they accept every variant in use (C-MODE-1).

## Normalisation

- C-NORM-1 to C-NORM-5, C-NORM-8 (256-character cap), C-NORM-7 (no padding) and C-NORM-9 (UF) apply.
- Separators (C-NORM-3): `.`, `-`, `/` and the ASCII space, at any position. The set is the union of the SP masks: the commercial mask uses `.`, the rural mask uses `-`, `.` and `/`. So `110-042-490-114` is also accepted.
- Case (C-NORM-5): ASCII `a`-`z` become upper case before any other check. So `p` becomes `P`.
- Alphabet: ASCII digits `0`-`9`, and the letter `P` only at position 1 of a 13-character value (R2). Any other letter is invalid.
- Length: 12 (commercial) or 13 (rural), after normalisation. A 12-character value starting with `P` is invalid. A 13-character value without a leading `P` is invalid.
- Canonical form (C-NORM-6): `110042490114` (commercial) or `P011004243002` (rural, `P` + 12 digits).
- Display mask: commercial `ddd.ddd.ddd.ddd` (`110.042.490.114`); rural `P-dddddddd.d/ddd` (`P-01100424.3/002`). In the contract the `P` of the rural mask is written as `d` (`d-dddddddd.d/ddd`), because each `d` prints the next canonical character and the `P` has to consume one character.
- There is no all-same-digits rule for SP (see Open points).

## Rules

| Id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `ie.R1` | UF (C-NORM-9): two ASCII letters, case-insensitive, edge spaces removed. A code that is not one of the 27, or a value that is not text: `invalid_argument`. The other 26 codes: `unsupported` (pending, see Open points). The UF is checked before the value, in every function (C-SIG-12). | `isValid`, `format`, `parse`, `generate` | `C-NORM-9`, `C-SIG-9`, `DEC-70` | convention | n/a |
| `ie.R2` | Shape (SP). After normalisation the value has one of two forms: (a) commercial or industrial: 12 digits; (b) rural producer: `P` followed by 12 digits (13 characters). Any other length or character, or a `P` outside position 1, makes the value invalid. | all | `sintegra-roteiros-2023`, SP items I and II (Format field); `dr-partb`, Part B, SP | consensus | read |
| `ie.R3` | Commercial DV1, position 9 (12 characters only). Weights 1, 3, 4, 5, 6, 7, 8, 10 on positions 1 to 8; s1 = sum; r1 = s1 mod 11; DV1 = r1 mod 10 (r1 = 10 gives 0). | `isValid`, `generate` | `sintegra-roteiros-2023`, SP item I, step a; `dr-partb`, Part B, SP; `ie-comparison`, section 2 | consensus | read |
| `ie.R4` | Commercial DV2, position 12 (12 characters only). Weights 3, 2, 10, 9, 8, 7, 6, 5, 4, 3, 2 on positions 1 to 11, with DV1 at position 9; s2 = sum; r2 = s2 mod 11; DV2 = r2 mod 10 (r2 = 10 gives 0). | `isValid`, `generate` | `sintegra-roteiros-2023`, SP item I, step b; `dr-partb`, Part B, SP; `ie-comparison`, section 2 | consensus | read |
| `ie.R5` | Rural producer DV, position 10 of 13 (13 characters only). The `P` has no weight. Weights 1, 3, 4, 5, 6, 7, 8, 10 on positions 2 to 9; s = sum; r = s mod 11; DV = r mod 10 (r = 10 gives 0). Positions 11 to 13 are not in the sum. | `isValid` | `sintegra-roteiros-2023`, SP item II (calculation); `dr-partb`, Part B, SP rural; `ie-comparison`, section 4 | consensus | read |
| `ie.R6` | Canonical form (`parse`, `format`): no separators, upper case, 12 digits or `P` + 12 digits. A lower-case `p` becomes `P` (C-NORM-5). | `format`, `parse` | `C-NORM-5`, `C-NORM-6` | convention | n/a |
| `ie.R7` | Mask (`format`): commercial `ddd.ddd.ddd.ddd` (`110.042.490.114`); rural `P-dddddddd.d/ddd` (`P-01100424.3/002`). In the contract the `P` is written as `d` (`d-dddddddd.d/ddd`), because each `d` prints the next character and the `P` has to consume one. | `format` | `sintegra-roteiros-2023`, examples printed in items I and II | consensus | read |
| `ie.R8` | Mode (`mode`, C-MODE-1). For SP, `permissive` and `strict` give the same answer: both forms come out of the current roteiro (items I and II), so `strict` accepts both. If a source shows the rural form is no longer issued, `strict` starts to refuse it: that is a rule change with its own DEC. | `isValid` | C-MODE-1, `DEC-65`, `DEC-59`, `sintegra-roteiros-2023` | convention | n/a |
| `ie.R9` | `format` and `parse` check the shape only (C-SIG-2). They do not check DV1, DV2 or the rural DV. | `format`, `parse` | `C-SIG-2`, `DEC-4` | convention | n/a |
| `ie.R10` | `generate` takes the options `uf` (default `null`: without a UF it draws a supported UF, C-SIG-9, DEC-26; today only SP) and `formatted` (default `false`). For `SP` it returns a commercial value: 8 base digits (positions 1 to 8) drawn uniformly, then DV1 at position 9 (R3), then positions 10 and 11 drawn uniformly, then DV2 at position 12 (R4). The roteiro does not say what positions 10 and 11 are; they are part of the number and of the DV2 sum, so drawing them uniformly is our choice. The value passes `isValid` in both modes. Canonical form (12 digits) unless `formatted: true`, which gives the R7 mask. Only the commercial form is generated. Other UFs give `unsupported` (R1) | generate | R3, R4, R7; C-SIG-5 (test data, may be a real register) | convention | n/a |

### Algorithm, step by step

All three digits are computed on the canonical value, with the same remainder rule (no default map, DEC-35):

1. Add `digit × weight` over the positions given (R3, R4 or R5). The `P` does not enter the sum.
2. Compute `r = s mod 11`.
3. The digit is the rightmost digit of `r`, that is `r mod 10`. Full map:

| r = s mod 11 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| DV | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 0 |

In SP, `r = 10` is the only special case: it gives `0`. There is no complement branch (`11 − r`) in SP.

Commercial example, `110.042.490.114` (the printed example in item I):

- Normalised: `110042490114`. Digits: 1 1 0 0 4 2 4 9 0 1 1 4.
- R3: 1·1 + 1·3 + 0·4 + 0·5 + 4·6 + 2·7 + 4·8 + 9·10 = 1 + 3 + 0 + 0 + 24 + 14 + 32 + 90 = 164. r1 = 164 mod 11 = 10. DV1 = 0. Position 9 is `0`: it matches.
- R4: 1·3 + 1·2 + 0·10 + 0·9 + 4·8 + 2·7 + 4·6 + 9·5 + 0·4 + 1·3 + 1·2 = 125. r2 = 125 mod 11 = 4. DV2 = 4. Position 12 is `4`: it matches.
- The printout writes `118` in step b. With 118 the remainder would be 8, and DV2 would be wrong. The correct sum is 125.

Rural example, `P-01100424.3/002` (the printed example in item II):

- Normalised: `P011004243002`. The eight base digits are `0 1 1 0 0 4 2 4`, the DV is `3` (position 10) and the last three are `002`.
- R5: 0·1 + 1·3 + 1·4 + 0·5 + 0·6 + 4·7 + 2·8 + 4·10 = 91. r = 91 mod 11 = 3. DV = 3. It matches.

Example of the rural `r = 10` branch: `P000000010001`. The eight base digits are `0 0 0 0 0 0 0 1`, with s = 10 · 1 = 10. r = 10, DV = 0, and the `0` matches position 10.

## Edge cases

- `""` and `"   "`: `isValid` gives `false`; `format` and `parse` give `invalid_input` (C-ERR-1). Convention.
- `"110.042.490.114"`, `"110042490114"`, `" 110042490114 "` and `"110-042-490-114"`: all normalise to `110042490114` and are valid. Separators and edge spaces (R2, C-NORM-2, C-NORM-3).
- `"P-01100424.3/002"`, `"p-01100424.3/002"` and `"P011004243002"`: valid (R5). Lower-case `p` is accepted only in the rural form, and becomes `P`.
- `"011004243002"`: 12 digits without `P`, so it is the commercial form. The expected DV2 is 7 and the value has 2: invalid (R4). It is not a rural form without `P`.
- `"P-01100424.3/999"`: valid. The last three digits are not in the sum (R5).
- `"110.042.490.11"` (11 digits) and `"1100424901140"` (13 digits): invalid by shape (R2). No padding and no cutting (C-NORM-7).
- `"P-01100424.3/00"` (P + 11 digits): invalid (R2).
- `"110.042.490.11A"` or any letter other than the leading `P`: invalid (R2). Upper or lower case makes no difference (C-NORM-5).
- Full-width digits, such as `１１０…`: invalid (C-NORM-4).
- A non-text value (`null`, a number) in a dynamic language: `isValid` gives `false`; `format` and `parse` give `invalid_input` (C-NORM-1).
- `"000000000000"`: passes R3 and R4, because both sums are 0. The printed rule accepts it. See Open points.
- `"000000010080"`: r1 = 10 and r2 = 10, so DV1 = 0 and DV2 = 0 (R3, R4). The case of both `r = 10` branches.
- UF: `"sp"` and `" SP "` count as SP (C-NORM-9). `"XX"` and `"SPX"` give `invalid_argument`. `"MG"` and the other 25 UFs give `unsupported`.
- `mode`: `strict` with SP gives the same answer as `permissive` (R8). A value other than `permissive` or `strict` gives `invalid_argument` (C-OPT-2). An unknown option key, such as `modo`, gives `invalid_argument` (C-OPT-1).
- A value with a wrong DV in `format` or `parse`: the output is normal, because those functions do not check DVs (R9).

## Examples

Each row is one case in `contract.json`, with its id. The "Case kind" column follows C-PROV-3. The table is generated from the contract cases.

| Case | Input | Function | Result | Rules | Case kind | Source |
|---|---|---|---|---|---|---|
| `ie.isValid.0001` | `110.042.490.114`, `SP` | isValid | true | R1, R2, R3, R4 | secondary | `sintegra-roteiros-2023`, SP, item I, exemplo 110.042.490.114 |
| `ie.isValid.0002` | `110042490114`, `SP` | isValid | true | R1, R2, R3, R4 | derived | ie.R3 (cálculo) |
| `ie.isValid.0003` | `P-01100424.3/002`, `SP` | isValid | true | R1, R2, R5 | secondary | `sintegra-roteiros-2023`, SP, item II, exemplo P-01100424.3/002 |
| `ie.isValid.0004` | `p-01100424.3/002`, `SP` | isValid | true | R1, R2, R5 | derived | ie.R5 (cálculo) |
| `ie.isValid.0005` | `P011004243002`, `SP` | isValid | true | R1, R2, R5 | derived | ie.R5 (cálculo) |
| `ie.isValid.0006` | `P-01100424.3/999`, `SP` | isValid | true | R1, R2, R5 | derived | ie.R5 (cálculo) |
| `ie.isValid.0007` | `P000000010001`, `SP` | isValid | true | R1, R2, R5 | derived | ie.R5 (cálculo) |
| `ie.isValid.0008` | `000000010080`, `SP` | isValid | true | R1, R2, R3, R4 | derived | ie.R3 (cálculo) |
| `ie.isValid.0009` | `000000000000`, `SP` | isValid | true | R1, R2, R3, R4 | derived | ie.R3 (cálculo) |
| `ie.isValid.0010` | `110.042.490.115`, `SP` | isValid | false | R1, R2, R4 | derived | ie.R4 (cálculo) |
| `ie.isValid.0011` | `110.042.491.114`, `SP` | isValid | false | R1, R2, R3 | derived | ie.R3 (cálculo) |
| `ie.isValid.0012` | `P-01100424.4/002`, `SP` | isValid | false | R1, R2, R5 | derived | ie.R5 (cálculo) |
| `ie.isValid.0013` | `011004243002`, `SP` | isValid | false | R1, R2, R4 | derived | ie.R4 (cálculo) |
| `ie.isValid.0014` | `110.042.490.11`, `SP` | isValid | false | R1, R2 | derived | ie.R2 (cálculo) |
| `ie.isValid.0015` | `1100424901140`, `SP` | isValid | false | R1, R2 | derived | ie.R2 (cálculo) |
| `ie.isValid.0016` | `P-01100424.3/00`, `SP` | isValid | false | R1, R2 | derived | ie.R2 (cálculo) |
| `ie.isValid.0017` | `110.042.490.11A`, `SP` | isValid | false | R1, R2 | derived | ie.R2 (cálculo) |
| `ie.isValid.0018` | `１１００４２４９０１１４`, `SP` | isValid | false | R1, R2 | convention | C-NORM-4 |
| `ie.isValid.0019` | `""`, `SP` | isValid | false | R2 | convention | C-SIG-1 |
| `ie.isValid.0020` | `   `, `SP` | isValid | false | R2 | convention | C-NORM-2 |
| `ie.isValid.0021` | `null`, `SP` | isValid | false | R2 | convention | C-NORM-1 |
| `ie.isValid.0022` | `110042490114`, `sp` | isValid | true | R1, R2, R3, R4 | convention | C-NORM-9 |
| `ie.isValid.0023` | ` 110042490114 `, `SP` | isValid | true | R2, R3, R4 | convention | C-NORM-2 |
| `ie.isValid.0024` | `110-042-490-114`, `SP` | isValid | true | R2, R3, R4 | convention | C-NORM-3 |
| `ie.isValid.0025` | `110042490114`, `XX` | isValid | `invalid_argument` | R1 | convention | C-NORM-9 |
| `ie.isValid.0026` | `110042490114`, `SPX` | isValid | `invalid_argument` | R1 | convention | C-NORM-9 |
| `ie.isValid.0027` | `110042490114`, `MG` | isValid | `unsupported` | R1 | convention | DEC-70 |
| `ie.isValid.0028` | `110042490114`, `SP`, `mode: strict` | isValid | true | R3, R4, R8 | convention | C-MODE-1 |
| `ie.isValid.0029` | `P011004243002`, `SP`, `mode: strict` | isValid | true | R5, R8 | convention | C-MODE-1 |
| `ie.isValid.0030` | `110042490115`, `SP`, `mode: strict` | isValid | false | R4, R8 | convention | C-MODE-1 |
| `ie.isValid.0031` | `110042490114`, `SP`, `mode: loose` | isValid | `invalid_argument` | R8 | convention | C-OPT-2 |
| `ie.isValid.0032` | `110042490114`, `SP`, `modo: strict` | isValid | `invalid_argument` | R8 | convention | C-OPT-1 |
| `ie.isValid.0033` | 257 × `1`, `XX` | isValid | `invalid_argument` | R1 | convention | C-SIG-12 |
| `ie.isValid.0034` | `null`, `MG` | isValid | `unsupported` | R1 | convention | C-SIG-12 |
| `ie.isValid.0035` | `null`, `XX` | isValid | `invalid_argument` | R1 | convention | C-SIG-12 |
| `ie.format.0001` | `110042490114`, `SP` | format | `110.042.490.114` | R1, R2, R6, R7 | derived | ie.R7 (cálculo) |
| `ie.format.0002` | `110.042.490.114`, `SP` | format | `110.042.490.114` | R1, R2, R6, R7 | convention | C-NORM-3 |
| `ie.format.0003` | `P011004243002`, `SP` | format | `P-01100424.3/002` | R1, R2, R6, R7 | derived | ie.R7 (cálculo) |
| `ie.format.0004` | `p-01100424.3/002`, `SP` | format | `P-01100424.3/002` | R1, R2, R6, R7 | convention | C-NORM-5 |
| `ie.format.0005` | `110042490115`, `SP` | format | `110.042.490.115` | R2, R7, R9 | convention | C-SIG-2 |
| `ie.format.0006` | `11004249011`, `SP` | format | `invalid_input` | R2 | convention | C-SIG-4 |
| `ie.format.0007` | `11004249011A`, `SP` | format | `invalid_input` | R2 | convention | C-NORM-3 |
| `ie.format.0008` | `P-01100424.3/00`, `SP` | format | `invalid_input` | R2 | convention | C-SIG-4 |
| `ie.format.0009` | `""`, `SP` | format | `invalid_input` | R2 | convention | C-ERR-1 |
| `ie.format.0010` | `null`, `SP` | format | `invalid_input` | R2 | convention | C-NORM-1 |
| `ie.format.0011` | `110042490114`, `XX` | format | `invalid_argument` | R1 | convention | C-NORM-9 |
| `ie.format.0012` | `110042490114`, `MG` | format | `unsupported` | R1 | convention | DEC-70 |
| `ie.format.0013` | 257 × `1`, `XX` | format | `invalid_argument` | R1 | convention | C-SIG-12 |
| `ie.format.0014` | `null`, `MG` | format | `unsupported` | R1 | convention | C-SIG-12 |
| `ie.parse.0001` | `110.042.490.114`, `SP` | parse | `110042490114` | R1, R2, R6 | convention | C-NORM-6 |
| `ie.parse.0002` | `P-01100424.3/002`, `SP` | parse | `P011004243002` | R1, R2, R6 | convention | C-NORM-6 |
| `ie.parse.0003` | `p-01100424.3/002`, `SP` | parse | `P011004243002` | R1, R2, R6 | convention | C-NORM-5 |
| `ie.parse.0004` | `110042490115`, `SP` | parse | `110042490115` | R2, R6, R9 | convention | C-SIG-2 |
| `ie.parse.0005` | `11004249011`, `SP` | parse | `invalid_input` | R2 | convention | C-ERR-1 |
| `ie.parse.0006` | `110042490114`, `XX` | parse | `invalid_argument` | R1 | convention | C-NORM-9 |
| `ie.parse.0007` | `110042490114`, `MG` | parse | `unsupported` | R1 | convention | DEC-70 |
| `ie.parse.0008` | `P011004243002`, `SP` | parse | `P011004243002` | R2, R6 | convention | C-NORM-6 |
| `ie.parse.0009` | 257 × `1`, `XX` | parse | `invalid_argument` | R1 | convention | C-SIG-12 |
| `ie.parse.0010` | `null`, `MG` | parse | `unsupported` | R1 | convention | C-SIG-12 |

Round-trip properties (C-SIG-3), which the cases above already cover for each input: `parse(format(x)) == parse(x)`, and `isValid(x) == isValid(parse(x)) == isValid(format(parse(x)))`. For example, `ie.format.0003` and `ie.parse.0002` together show `format(parse("P-01100424.3/002")) = "P-01100424.3/002"`. The properties as `property` cases (`formatParseRoundTrip`, `generateIsValid`) need contract cases, which this change does not add (open point 7).

## Open points

1. **The other 26 UFs: product decision, pending decision DEC-84.** Today all give `unsupported` (R1). Options: (a) `unsupported` until each UF has its rule written; (b) apply the consensus rules of `dr-partb` to the 26 UFs now; (c) accept any value of the right shape in those UFs, without a DV. Recommendation: (a). Option (b) has no act read, and `ie-comparison` (section 3) lists disagreements between sources for several UFs. Option (c) would give `true` for numbers with a wrong DV, which C-SIG-1 and DEC-70 do not allow. The cases tagged `uf-on-hold` are the ones that change if the decision changes.
2. **All-zero number: pending decision DEC-84.** `000000000000` passes the printed rule (R3, R4). DEC-62 does not extend the all-zero rule to domains whose sources do not state it. Recommendation: let the printed rule stand (case `ie.isValid.0009` pins `true`) until a SEFAZ-SP source says otherwise. If the product wants zeros refused, that is a new rule with its own DEC, and the case changes.
3. **Leading zero of the rural base: pending decision DEC-84.** The printed pattern is `P0MMMSSSS`, with the first base digit fixed at 0. The rule accepts the eight digits as free, because the printout gives a pattern and not a written rule. Recommendation: do not require the zero until a written source says so.
4. **Mode in SP.** `strict` and `permissive` give the same answer (R8), because the current roteiro issues both forms. The rural form rests only on the 2023 printed roteiro. If CAT 153/2011 (not read) says the producer register is no longer issued, R8 changes, with a DEC.
5. **Official SP source.** The SP rule is `consensus` (DEC-59). To become `official`, a SEFAZ-SP act has to be read: CAT 141/2010, CAT 153/2011, or the SEFAZ-SP consistency routine (`portal.fazenda.sp.gov.br/servicos/icms/Paginas/sintegra-rotina-consistencia.aspx`), cited in `ie-comparison` but without an id in `sources.json`. This document does not create the id: see the pilot report.
6. **Printing errors.** Step b of item I says `118` (the sum is 125). The last line of item II says `P-011000424.3/002`, with one extra zero. Neither is a test case.
7. **`ie.generate` (R10) is written.** The `property` cases (every generated value is valid; `formatParseRoundTrip`) go into contract cases in a later change. This document adds no contract case.
8. **Mask with `d` in place of `P`** is a contract format choice (see R7 and Normalisation). The printed mask is `P-dddddddd.d/ddd`.
