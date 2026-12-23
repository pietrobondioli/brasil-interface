# Vehicle Identification Number (`vin`)

> Catalog (generated, do not edit): family `vehicles` · `vin.isValid` (consensus, read)

> This PT-BR text is the normative one (C-DOC-1). It must carry the same rule ids as `rules.pt-br.md`. This English text is a translation.

## What it is

The VIN (chassi, for the Contran) is the 17-character number that identifies a vehicle. It has three sections: WMI (positions 1 to 3, the manufacturer), VDS (4 to 9, the vehicle description) and VIS (10 to 17, the production sequence). Position 10 is the model year code. Resolution CONTRAN 968/2022 defines the number. The technical standard for marking it is ABNT NBR 6066:2022, which is paid and has not been read. ISO 3779 is its basis, also paid and not read. The check digit in position 9 is not required in Brazil. It is checked only in `strict` mode, which is optional (DEC-65).

## Sources

| Id | Source | Tier | Location | Status | Notes |
|---|---|---|---|---|---|
| `res-contran-968-2022` | Resolution CONTRAN 968, of 20 June 2022 (VIN) | 1 | Art. 3º, I (17 characters); art. 5º, §3º (position 10 by NBR 6066:2022); art. 5º, §4º; Annex, item 3.1.3 | read | Text read from the archived PDF. Does not carry the model year code table or the transliteration table |
| `dr-a10` | Secondary research compilation (Dec 2026), section A10 (plates and VIN) | 2 | Section A10: ISO 3779 weights, mod 11, X; alphabet without I, O and Q | read | Cites ISO 3779 but does not reproduce its text |
| `wikipedia-vin` | Wikipedia, "Vehicle identification number" (en) | 3 | "Transliterating the numbers" (value table); "Weights used in calculation" (weight table); "Model year encoding"; "Worked example"; example VINs | read | Public description. Not ISO 3779 or NBR 6066. Source of the values in R2, R4, R6, R7 and R8 |
| `iso-3779` | ISO 3779:2009 (paid standard) | 2 | Not read | unconfirmed | Not read. Cited only by `dr-a10` |
| `abnt-nbr-6066-2022` | ABNT NBR 6066:2022 (paid standard) | 2 | Not read | unconfirmed | Not read. Cited by Resolution CONTRAN 968/2022, art. 5º, §3º |

What the sources **do not** settle: the text of ISO 3779 and NBR 6066 has not been read. So the model year code rule (R4) and the transliteration rule (R8) come from the public Wikipedia description, and the standard stays unread. Wikipedia gives the transliteration table, the weight table, the worked example and the model year rule. The example VINs used as vectors also come from it.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `vin.isValid` | predicate | `(value: string, options?) -> bool` | `mode` (`permissive` default, or `strict`) | `invalid_argument` (only for a wrong `mode`); none for the value (returns `false`) |

## Normalisation

- C-NORM-1, C-NORM-2, C-NORM-4, C-NORM-5, C-NORM-7 and C-NORM-8 apply.
- Separators (C-NORM-3): only the ASCII space. Hyphen, dot and slash are invalid. Art. 5º, §2º, of the Resolution allows "divisores ou caracteres especiais" in the marking, but does not say which. So only the space is accepted (see Open points).
- Case (C-NORM-5): ASCII letters `a`-`z` become uppercase.
- Alphabet: `A`-`H`, `J`-`N`, `P`, `R`-`Z` and `0`-`9`. I, O and Q are not used (`vin.R2`).
- Length: exactly 17 characters after normalisation (`vin.R1`). No padding (C-NORM-7).
- Canonical form: 17 characters, uppercase, no spaces. Example: `1M8GDM9AXKP042788`.

## Rules

| Id | Statement | Applies to | Source (id + location) | Provenance | Status |
|---|---|---|---|---|---|
| `vin.R1` | After normalisation, the VIN has 17 characters | isValid | `res-contran-968-2022` (art. 3º, I: "combination of 17 characters") | official | read |
| `vin.R2` | The characters are `A`-`H`, `J`-`N`, `P`, `R`-`Z` and `0`-`9`. Letters I, O and Q are not used | isValid | `wikipedia-vin` ("I, O, and Q are not allowed in a valid VIN"); `dr-a10` (A10, citing ISO 3779); `iso-3779` (not read) | consensus | read; ISO not read |
| `vin.R3` | The 10th position is the model year code, and may be alphanumeric (art. 5º, §3º; Annex, item 3.1.3). The library does not check the code against the manufacture year, because the input does not carry that year (art. 5º, §4º) | isValid | `res-contran-968-2022` (art. 5º, §§3º and 4º; Annex, 3.1.3) | official | read |
| `vin.R4` | Model year codes accepted in the 10th position are `A`-`H`, `J`-`N`, `P`, `R`-`T`, `V`-`Y` and `1`-`9` (30 codes). U, Z and 0 are not model year codes | isValid | `wikipedia-vin` ("Model year encoding": U, Z and 0 are not used for the year); `abnt-nbr-6066-2022` (not read) | consensus | read; NBR not read |
| `vin.R5` | Mode `permissive` (default): `isValid` returns `true` when R1 to R4 hold, without checking the 9th position. Otherwise it returns `false` | isValid | DEC-65; C-MODE-1; R9 | convention | n/a |
| `vin.R6` | Mode `strict`: besides R1 to R4, the 9th position must equal the digit from R7. If it does not match, it returns `false` | isValid | `wikipedia-vin` ("North American check digits"; "Check-digit calculation"); `dr-a10` (A10: weights and the X rule); DEC-65 | consensus | read |
| `vin.R7` | Digit for R6. Each character becomes a value (R8) and is multiplied by its position weight. Weights: 8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2 (positions 1 to 17). S = sum. r = S mod 11. Digit = `X` if r = 10, else r. Position 9 has weight 0, so it does not enter the sum | isValid (strict) | `wikipedia-vin` ("Weight factor table"; worked example); `dr-a10` | consensus | read |
| `vin.R8` | Value of each character: digits are their own number. Letters: A1 B2 C3 D4 E5 F6 G7 H8 J1 K2 L3 M4 N5 P7 R9 S2 T3 U4 V5 W6 X7 Y8 Z9 | isValid (strict) | `wikipedia-vin` ("Transliterating the numbers" table; "S is 2, and not 1"); `abnt-nbr-6066-2022` (not read) | consensus | read; NBR not read |
| `vin.R9` | The 9th position is not checked in `permissive` mode. The text of the Resolution read does not require a check digit | isValid | `res-contran-968-2022` (no digit rule in the text read); `dr-a10` (A10: "does not require a check digit in position 9") | convention | n/a |

Worked example (`1M8GDM9AXKP042788`, `strict` mode). Wikipedia gives the example as `1M8GDM9A_KP042788`, with the digit to compute. The calculation gives X:

| Position | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Character | 1 | M | 8 | G | D | M | 9 | A | X | K | P | 0 | 4 | 2 | 7 | 8 | 8 |
| Value (R8) | 1 | 4 | 8 | 7 | 4 | 4 | 9 | 1 | 7 | 2 | 7 | 0 | 4 | 2 | 7 | 8 | 8 |
| Weight (R7) | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 10 | 0 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 |
| Product | 8 | 28 | 48 | 35 | 16 | 12 | 18 | 10 | 0 | 18 | 56 | 0 | 24 | 10 | 28 | 24 | 16 |

- S = sum of the products = 351. Position 9 enters with product 0.
- r = 351 mod 11 = 10. Digit = X, equal to the actual position 9. R6 holds.
- In `permissive`, the same VIN is also valid (R5), because position 9 is not checked.

## Edge cases

- `"1m8gdm9axkp042788"`: valid in `strict`. Case is normalised (C-NORM-5).
- `"1M8GDM9A XKP042788"`: valid in `strict`. The space is a separator (C-NORM-3, convention).
- `"1M8GDM9A0KP042788"`: valid in `permissive`, invalid in `strict`. A wrong position 9 is not checked in the default mode (R5, R6).
- `"SGZCZ43D13S812715"`: valid in `permissive` (R5), invalid in `strict`. The `S` is worth 2, not 1 (R8). Wikipedia says this VIN is incorrect.
- `"WP0ZZZ99ZTS392124"` and `"KLATF08Y1VB363636"`: valid in `permissive` (R1, R4). Invalid in `strict`. Wikipedia says they do not pass the North American check-digit verification (R6). They are not North American VINs, so a `strict` failure here is not evidence that R8 is wrong.
- `"1M8GDM9AXUP042788"`: invalid (R4). `U` is not a model year code.
- `"1M8GDM9AIKP042788"`: invalid (R2). `I` is not used.
- `"1M8GDM9AXKP04278"` (16 characters): invalid (R1).
- Unknown mode (`mode` = `"loose"`): `invalid_argument` error.

## Examples

The vectors come from Wikipedia, except where they are marked as derived.

| Input | Mode | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `5GZCZ43D13S812715` | permissive | true | R1, R2, R4, R5, R8 | secondary | Wikipedia, "valid VINs 5GZCZ43D13S812715" |
| `5GZCZ43D13S812715` | strict | true | R6, R7, R8 | secondary | Wikipedia, "correct with leading five" |
| `SGZCZ43D13S812715` | strict | false | R6, R8 | secondary | Wikipedia, "incorrect with leading character S" |
| `SGZCZ43D13S812715` | permissive | true | R5, R8 | derived | passes R1 to R4 |
| `1M8GDM9AXKP042788` | strict | true | R6, R7, R8 | secondary | Wikipedia, worked example (X) |
| `WP0ZZZ99ZTS392124` | permissive | true | R1, R3, R4, R5 | secondary | Wikipedia, Porsche image |
| `WP0ZZZ99ZTS392124` | strict | false | R6 | secondary | Wikipedia, "do not pass the North American check-digit" |
| `KLATF08Y1VB363636` | permissive | true | R1, R4, R5 | secondary | Wikipedia, GM-T image |
| `KLATF08Y1VB363636` | strict | false | R6 | secondary | Wikipedia, "do not pass the North American check-digit" |
| `1M8GDM9A0KP042788` | permissive | true | R5 | derived | position 9 changed |
| `1M8GDM9A0KP042788` | strict | false | R6 | derived | position 9 changed |
| `1M8GDM9AXKP04278` | permissive | false | R1 | derived | 16 characters |
| `1M8GDM9AIKP042788` | permissive | false | R2 | derived | letter I |
| `1M8GDM9AXUP042788` | permissive | false | R4 | derived | model year code U |
| `1m8gdm9axkp042788` | strict | true | R1, R6 | convention | C-NORM-5 |
| `1M8GDM9A XKP042788` | strict | true | R6 | convention | C-NORM-3 |
| `1M8GDM9AXKP042788` | loose | error `invalid_argument` | R5 | convention | unknown mode |

## Open points

1. **ISO 3779 and NBR 6066:2022 not read.** Both are paid. Until they are read, R2, R4 and R8 rest on the public Wikipedia description and on the citation in `dr-a10`.
2. **Position 9 check digit** (DEC-65). The public description (Wikipedia) says the digit is required in North America and China, but not in Europe. The library checks the digit only in `strict`, and there it applies to any origin.
3. **Separators.** Only the space is accepted. The Resolution allows "divisores ou caracteres especiais" in the marking without saying which, so refusing other separators is a convention.
4. **Manufacture year.** The input does not carry the manufacture year, so the 10th-position code is not checked against it (R3).
