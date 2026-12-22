# Vehicle Identification Number (`vin`)

> Catalog (generated, do not edit): family `vehicles` · `vin.isValid` (consensus, unconfirmed, no contract yet)

> This PT-BR text is the normative one (C-DOC-1). It must carry the same rule ids as `rules.pt-br.md`. This English text is a translation.

## What it is

The VIN (the chassis number, in Contran's terms) is the 17-character number that identifies a vehicle. It has three sections: WMI (positions 1 to 3, the manufacturer), VDS (4 to 9, the vehicle description) and VIS (10 to 17, the production sequence). Position 10 is the model-year code. Contran Resolution 968/2022 defines the number. The engraving technical standard is ABNT NBR 6066:2022, which is paid and was not read. ISO 3779 is its base. Brazil does not require the check digit at position 9. It is checked only in `strict` mode, which is optional (DEC-65).

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `res-contran-968-2022` | Contran Resolution 968, of 20 June 2022 (VIN) | 1 | Art. 3, I (17 characters); art. 5, §3 (position 10, model year, per NBR 6066:2022); art. 5, §4 (model year and manufacturing year); Annex, item 3.1.3 (position 10) | read | Text read from the archived PDF. The text has no check-digit rule and no year-code table. Those are in NBR 6066:2022 (paid, not read) |
| `dr-a10` | Secondary research compilation (Dec 2026), section A10 (plates and VIN) | 2 | Section A10: ISO 3779 weights (8,7,6,5,4,3,2,10,0,9,8,7,6,5,4,3,2), mod 11, 10 → X; alphabet without I, O and Q; no position-9 rule in Brazil | read | Cites ISO 3779 but does not reproduce its text. Checked for internal consistency, not as an authority |

What the sources do **not** settle: the year-code table (R4), the transliteration table for the check digit calculation (R8), and the text of ISO 3779. R4 and R8 are our reading, marked `unconfirmed`.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `vin.isValid` | predicate | `(value: string, options?) -> bool` | `mode` (`permissive` default, or `strict`) | `invalid_argument` (only for a wrong `mode`); none for the value (returns `false`) |

## Normalisation

- C-NORM-1, C-NORM-2, C-NORM-4, C-NORM-5, C-NORM-7 and C-NORM-8 apply.
- Separators (C-NORM-3): only the ASCII space. Hyphen, dot and slash are invalid. Art. 5, §2, of the Resolution allows "dividers or special characters" in engraving, but does not name them. So only the space is accepted (see Open points).
- Case (C-NORM-5): ASCII letters `a`-`z` become upper case.
- Alphabet: `A`-`H`, `J`-`N`, `P`, `R`-`Z` and `0`-`9`. I, O and Q are not used (`vin.R2`).
- Length: exactly 17 characters after normalisation (`vin.R1`). No padding (C-NORM-7).
- Canonical form: 17 upper-case characters, no spaces. Example: `1HGCM82633A004352`.

## Rules

| Id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `vin.R1` | After normalisation the VIN has 17 characters | isValid | `res-contran-968-2022` (art. 3, I: "combination of 17 characters") | official | read |
| `vin.R2` | The characters are `A`-`H`, `J`-`N`, `P`, `R`-`Z` and `0`-`9`. The letters I, O and Q are not used | isValid | `dr-a10` (section A10, citing ISO 3779, which excludes I, O and Q); NBR 6066:2022 not read | consensus | cited |
| `vin.R3` | Position 10 is the model-year code, and it may be alphanumeric (art. 5, §3; Annex, item 3.1.3). The library does not check it against the manufacturing year, because the input does not carry that year (art. 5, §4) | isValid | `res-contran-968-2022` (art. 5, §§3 and 4; Annex, 3.1.3) | official | read |
| `vin.R4` | The year codes accepted at position 10 are `A`-`H`, `J`-`N`, `P`, `R`-`Y` and `1`-`9` (30 codes). U, Z and 0 are not year codes. Our reading of the ISO 3779 table. NBR 6066:2022 was not read | isValid | No source we read has the table. Our reading of ISO 3779 (cited by `dr-a10`) | consensus | unconfirmed |
| `vin.R5` | `permissive` mode (default): `isValid` returns `true` when R1 to R4 hold, without checking position 9. Otherwise it returns `false` | isValid | DEC-65; C-MODE-1; R9 | convention | n/a |
| `vin.R6` | `strict` mode: in addition to R1 to R4, position 9 must equal the digit from R7. If not, it returns `false` | isValid | `dr-a10` (section A10: weights and the X rule, citing ISO 3779); DEC-65 | consensus | cited |
| `vin.R7` | The digit of R6. Each character becomes a value (R8) and is multiplied by the weight of its position. Weights: 8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2 (positions 1 to 17). S = sum. r = S mod 11. Digit = `X` if r = 10, otherwise r. Position 9 has weight 0, so it adds nothing to the sum | isValid (strict) | `dr-a10` (section A10: weights, mod 11, `X`) | consensus | cited |
| `vin.R8` | Value of each character: digits are their own number. Letters: A1 B2 C3 D4 E5 F6 G7 H8 J1 K2 L3 M4 N5 P7 R9 S2 T3 U4 V5 W6 X7 Y8 Z9 | isValid (strict) | No source we read has the table. Our reading of ISO 3779 | consensus | unconfirmed |
| `vin.R9` | Position 9 is not checked in `permissive` mode. The text of the Resolution we read does not require a check digit | isValid | `res-contran-968-2022` (no digit rule in the text read); `dr-a10` (section A10: "does not require a check digit at position 9") | convention | n/a |

Worked example (`1HGCM82633A004352`, `strict` mode). Position 9 is `3`, and the calculated digit is also `3`:

| Position | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Character | 1 | H | G | C | M | 8 | 2 | 6 | 3 | 3 | A | 0 | 0 | 4 | 3 | 5 | 2 |
| Value (R8) | 1 | 8 | 7 | 3 | 4 | 8 | 2 | 6 | 3 | 3 | 1 | 0 | 0 | 4 | 3 | 5 | 2 |
| Weight (R7) | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 10 | 0 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 |
| Product | 8 | 56 | 42 | 15 | 16 | 24 | 4 | 60 | 0 | 27 | 8 | 0 | 0 | 20 | 12 | 15 | 4 |

- S = sum of the products = 311. Position 9 enters with product 0.
- r = 311 mod 11 = 3. Digit = 3, which equals the real position 9. R6 holds.
- In `permissive` mode the same VIN is also valid (R5), because position 9 is not checked.

## Edge cases

- `""` and `"   "`: `isValid` false (R1). Convention.
- `"1HGCM826 33A004352"` (space inside): valid. The space is a separator (C-NORM-3).
- `"1hgcm82633a004352"`: valid. Case becomes upper case (C-NORM-5).
- `"1HGCM82633A00435"` (16 characters) and `"1HGCM82633A0043522"` (18): invalid (R1). No padding.
- `"1HGCM82633A0O4352"`: invalid (R2). The letter `O` is not in the VIN alphabet.
- `"1HGCM8263UA004352"`: invalid (R4). Position 10 is `U`, which is not a year code.
- `"1HGCM82633A004353"`: valid in `permissive` (R5), and invalid in `strict` (R6). Position 9 is `3`, but the calculated digit is `5` (sum 313).
- `"1M8GDM9AXKP042788"`: valid in `strict`. The sum gives remainder 10, and the calculated digit is `X`, which equals position 9.
- `mode: "loose"`: `invalid_argument` with `field: "mode"` (C-OPT-2). It is not `false`.
- A value of more than 256 characters: `isValid` false without more work (C-NORM-8).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `1HGCM82633A004352` | isValid (permissive) | true | R1-R5, R9 | derived | computed from R1 to R5 |
| `1HGCM82633A004352` | isValid (strict) | true | R1-R7 | derived | sum 311, remainder 3, digit 3 |
| `1HGCM82633A004353` | isValid (permissive) | true | R1-R5 | derived | position 9 is not checked |
| `1HGCM82633A004353` | isValid (strict) | false | R6, R7 | derived | check digit should be 5 |
| `1M8GDM9AXKP042788` | isValid (strict) | true | R6, R7 | derived | remainder 10, digit `X` |
| `1HGCM8263UA004352` | isValid | false | R4 | derived | position 10 is `U` |
| `1HGCM82633A0O4352` | isValid | false | R2 | derived | letter `O` |
| `1HGCM82633A00435` | isValid | false | R1 | derived | 16 characters |
| `1HGCM82633A004352` | isValid (mode: "loose") | `invalid_argument` error | C-OPT-2; C-MODE-1 | convention | unknown option value |

## Open points

1. **NBR 6066:2022 not read** (R4). The year-code table is our reading of ISO 3779. Next step: read NBR 6066:2022 or ISO 3779, or keep R4 as `unconfirmed`.
2. **ISO 3779 transliteration** (R8). The table is our reading. Without the standard read, `strict` mode has `consensus` provenance with `unconfirmed` status.
3. **Engraving dividers** (art. 5, §2). The Resolution allows dividers but does not name them. Only the space is accepted. Next step: find the list in NBR 6066:2022.
4. **Manufacturing year** (art. 5, §4). The library does not receive the manufacturing year, so it does not check that the model year is within one year of it.
5. **Brazilian WMI ranges** (`dr-a10`: 9A to 9E, 91 to 90). They are not checked. Out of scope for this function.
