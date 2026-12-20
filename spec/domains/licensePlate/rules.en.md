# Vehicle plate (`licensePlate`)

> Provenance: **consensus** (the domain takes the weakest: `convertToMercosul`; `isValid`, `format`, `generate` and `getFormat` are **official**) · Source status: **read** (format), **report** (conversion) · Family: `vehicles` · Catalog: `licensePlate.isValid`, `licensePlate.format`, `licensePlate.generate`, `licensePlate.getFormat`, `licensePlate.convertToMercosul`, `licensePlate.parse` · Status: ship
>
> PT-BR is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.

## What it is

The vehicle identification plate (PIV) has 7 characters. There are two formats in use. The Mercosul format, `LLLNLNN` (three letters, one digit, one letter, two digits), is the one for plates issued under CONTRAN Resolution 969/2022, in force since 01/07/2022 (`dr-a10`). The old format, `LLLNNNN` (three letters and four digits), is still valid. The plate has no check digit. This document covers the shape, the display mask and the conversion. It does not say whether a plate exists or belongs to a vehicle.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `res-contran-969-2022` | CONTRAN Resolution 969/2022 (PIV) | 1 | Art. 1; Art. 2 §3 and §4; Annex I item 1.2 | read | Annex I gives the format `LLLNLNN` and says the combination is random, controlled by the national traffic authority. Art. 1 and Art. 2 §3 keep the old plate valid. Art. 1 writes the old plate as `AAA-1111`. Art. 2 §4 says the 2nd digit is replaced on conversion, "per Anexo II". Annex II was not extracted |
| `res-contran-231-2007` | CONTRAN Resolution 231/2007 | 1 | Art. 1 | read | Old format: 3 letters (from 26, repetition allowed) and 4 digits. Not in `sources.json`: proposed (see Open points, item 8) |
| `dr-a10` | Deep research, section A10 | 2 | `deep-research.txt` lines 241-253 | read | Regex `LLLNLNN`, in-force date, map 0-9 to A-J in the 5th position (Tier 2, Annex II not seen) |

What the sources do **not** settle: Annex II (the conversion table) was not extracted. The conversion map comes only from `dr-a10`. No source we read says that any letter is left out of plates (see Open points, item 3).

Wrong citations, do not re-add: CONTRAN Res. 780/2019 (DOU link dead, `sources-2.md` line 048; its revocation by 969/2022 comes only from secondary sources, unconfirmed).

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `licensePlate.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |
| `licensePlate.format` | format | `(value: string) -> string` | none | `invalid_input` |
| `licensePlate.generate` | generate | `(options?) -> string` | `formatted: bool = false`; `format: string = "mercosul"` (`"mercosul"` or `"legacy"`, our name) | none |
| `licensePlate.getFormat` | inspect | `(value: string) -> { format: string }` | none | `invalid_input` |
| `licensePlate.convertToMercosul` | convert | `(value: string) -> string` | none | `invalid_input` |
| `licensePlate.parse` | parse | `(value: string) -> string` | none | `invalid_input` (behaviour doc: later phase) |

## Normalisation

- C-NORM-1 to C-NORM-4 and C-NORM-8 apply.
- Separators (C-NORM-3): `-` and ASCII space, at any position (R2).
- Case (C-NORM-5, DEC-13): upper-case `A`-`Z` only (R3).
- Alphabet: ASCII letters `A`-`Z` and ASCII digits `0`-`9`.
- Length: 7 characters after normalisation. No padding (C-NORM-7).
- Canonical form (C-NORM-6): 7 characters, no separator: `ABC1D23`, `ABC1234`.
- Display mask (R8): old `AAA-1111`; Mercosul `AAA1A11`.

Positions by format:

| Position | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| Mercosul `LLLNLNN` | letter | letter | letter | digit | letter | digit | digit |
| Old `LLLNNNN` | letter | letter | letter | digit | digit | digit | digit |

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `licensePlate.R1` | After normalisation the value has 7 ASCII characters, upper-case letters and digits, no separator | all | C-NORM-5, C-NORM-6 | convention | - |
| `licensePlate.R2` | Separators are `-` and space, at any position and any number of times. Any other character makes the value invalid | all | C-NORM-3; `res-contran-969-2022` Art. 1 (spelling `AAA-1111`) | convention | - |
| `licensePlate.R3` | A lower-case letter is invalid. The value is not converted to upper case | all | C-NORM-5, DEC-13 | convention | - |
| `licensePlate.R4` | Mercosul format `LLLNLNN`: positions 1-3 letters `A`-`Z`; position 4 digit; position 5 letter `A`-`Z`; positions 6-7 digits | isValid, format, getFormat, convertToMercosul, generate | `res-contran-969-2022` Annex I item 1.2; `dr-a10` A10 | official | read |
| `licensePlate.R5` | Old format `LLLNNNN`: positions 1-3 letters `A`-`Z`; positions 4-7 digits | isValid, format, getFormat, convertToMercosul, generate | `res-contran-231-2007` Art. 1 | official | read |
| `licensePlate.R6` | `isValid` is true if the value, after R1 to R3, matches R4 or R5. An old-format plate stays valid | isValid | `res-contran-969-2022` Art. 1 and Art. 2 §3 | official | read |
| `licensePlate.R7` | The plate has no check digit. No arithmetic on the digits enters `isValid` (C-SIG-2) | isValid, generate | `res-contran-969-2022` Annex I item 1.2 ("combinação aleatória"); our reading | official | read |
| `licensePlate.R8` | `format` returns the mask of the format: old `AAA-1111`; Mercosul `AAA1A11`. It first checks R4 or R5; if that fails, `invalid_input`. The old mask comes from the spelling in Art. 1. The Mercosul mask is our choice | format | `res-contran-969-2022` Art. 1 (old); none for Mercosul | convention | - |
| `licensePlate.R9` | `getFormat` returns `{ format: "mercosul" }` or `{ format: "legacy" }` for a value that matches R4 or R5. Any other value: `invalid_input` (C-SIG-6). Return type: see Open points, item 5 | getFormat | C-SIG (kind `inspect`) | convention | - |
| `licensePlate.R10` | `convertToMercosul` of an old-format plate (R5 after R1 to R3) returns the Mercosul form: position 5 (the 2nd digit) becomes a letter by the map below; the other positions stay | convertToMercosul | `dr-a10` A10 (Tier 2); `res-contran-969-2022` Art. 2 §4 (2nd digit replaced, "per Anexo II") | consensus | report |
| `licensePlate.R11` | `convertToMercosul` of a Mercosul plate returns the canonical form, the plate unchanged (idempotent) | convertToMercosul | convention | convention | - |
| `licensePlate.R12` | `convertToMercosul` of a value outside R4 and R5: `invalid_input` | convertToMercosul | C-SIG (kind `convert`) | convention | - |
| `licensePlate.R13` | `generate` returns a plate that matches R4 (`format` default `"mercosul"`) or R5 (`format: "legacy"`). Each character is drawn uniformly from its class (letter or digit). Canonical form, unless `formatted: true` (R8 mask) | generate | `res-contran-969-2022` Annex I ("combinação aleatória") for the random draw; default format and uniformity: convention | convention | - |

Conversion map of R10 (position 5, complete; no default map):

| Digit in position 5 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|---|
| Letter in position 5 | A | B | C | D | E | F | G | H | I | J |

Worked example: `ABC1234`. Position 5 is `2`, which becomes `C`. Result: `ABC1C34`.

## Edge cases

- `""` and `"   "`: `isValid` false; `format`, `getFormat` and `convertToMercosul` raise `invalid_input` (R1). Convention.
- `"ABC-1234"`, `"ABC 1234"`, `" ABC1D23 "`: valid (R2). Convention.
- `"ABC/1234"` and `"ABC.1234"`: invalid (R2). Convention.
- `"abc1d23"`: invalid (R3). Convention. See Open points, item 1.
- `"ABC1DE3"` (letter in position 6) and `"AB1C234"` (digit in position 3): invalid (R4, R5).
- `"ABC123"` (6 characters) and `"ABC12345"` (8): invalid (R4, R5). No padding and no truncation (C-NORM-7).
- `"ABC1Ç23"` or `"ABC١D23"` (Arabic-Indic digit): invalid (C-NORM-4).
- `"ABC1234"` and `"ABC1D23"`: both valid (R6). The old plate stays valid.
- A value longer than 256 characters: `isValid` false without further work (C-NORM-8).
- Letter exclusion: none applied. No source we read excludes letters from plates. The ISO 3779 rule (no I, O or Q) is for the VIN and does not carry over to plates without a source (Open points, item 3).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `ABC1D23` | isValid | true | R4 | derived | computed from R4 |
| `ABC1234` | isValid | true | R5, R6 | derived | computed from R5 |
| `ABC-1234` | isValid | true | R2, R5 | convention | C-NORM-3 |
| `abc1d23` | isValid | false | R3 | convention | C-NORM-5 |
| `ABC1DE3` | isValid | false | R4 | derived | position 6 must be a digit |
| `ABC12345` | isValid | false | R4, R5 | derived | 8 characters |
| `AB1C234` | isValid | false | R4, R5 | derived | position 3 must be a letter |
| `ABC1234` | format | `ABC-1234` | R8 | derived | old mask (Art. 1) |
| `ABC1D23` | format | `ABC1D23` | R8 | convention | Mercosul mask is our choice |
| `ABC1D23` | getFormat | `{ format: "mercosul" }` | R9 | convention | return type (item 5) |
| `ABC1234` | getFormat | `{ format: "legacy" }` | R9 | convention | return type (item 5) |
| `ABC123` | getFormat | error `invalid_input` | R9 | convention | C-SIG-6 |
| `ABC1234` | convertToMercosul | `ABC1C34` | R10 | derived | map of R10 (label report) |
| `ABC1034` | convertToMercosul | `ABC1A34` | R10 | derived | 0 becomes A |
| `ABC1934` | convertToMercosul | `ABC1J34` | R10 | derived | 9 becomes J |
| `ABC-1234` | convertToMercosul | `ABC1C34` | R2, R10 | derived | normalised first |
| `ABC1D23` | convertToMercosul | `ABC1D23` | R11 | convention | idempotent |
| `ABC123` | convertToMercosul | error `invalid_input` | R12 | convention | C-SIG (kind convert) |
| - | generate | 7 characters, `isValid` true, matches R4 | R13 | model | property (oracle) |
| `{format: "legacy"}` | generate | matches R5, `isValid` true | R13 | model | property |

Properties (conformance, C-SIG-3): for every valid `x`, `isValid(format(x))` is true and `format(x)` normalises to the same canonical form. For every old-format `x`, `convertToMercosul(x)` matches R4 and `isValid` is true.

## Open points

1. **Lower case (C-NORM-5, DEC-13).** By convention, `abc1d23` is invalid. For plates this is hostile: someone who types lower case gets an error. Pietro may choose to accept lower case and upper-case it before checking. That changes R3 and the C-NORM-5 convention for every domain with letters. Decision: Pietro.
2. **Old plate in `isValid` (R6).** The summary (contract impact 19) names only `LLLNLNN`. Res. 969/2022 keeps the old plate valid (Art. 1, Art. 2 §3). This document accepts both formats. If Pietro wants Mercosul only, R6 changes and `getFormat` of an old plate stops being a success.
3. **Letter exclusion.** No source we read says any letter is left out of plates. Annex I says only "combinação aleatória". Unconfirmed. The VIN excludes I, O and Q under ISO 3779 (Res. 968/2022, from the report); that does not carry over to plates without a source.
4. **Annex II (conversion).** Not extracted. R10 is `consensus` and `report`: only `dr-a10` has the 0-to-J map. The summary (contract impact 19) says `convertToMercosul` waits for Annex II. Decision: ship with `consensus`, or hold the function until Annex II is read.
5. **Return type of `getFormat`.** The task brief asks for the string `"mercosul"` or `"legacy"`. The C-SIG convention (kind `inspect`) asks for a Record, as `cpf.getInfo` does. This document uses `{ format: ... }`. The field name `format` is ours. Decision: Pietro, or change the type in C-SIG.
6. **Default and option of `generate`.** The Mercosul default and the `format` option are convention. A generated plate can belong to a real vehicle. C-SIG-5 asks for a "test data only" label on documents only. Decide whether a generated plate also carries that label.
7. **Mercosul mask (R8)** `AAA1A11` is convention. No source we read gives a display mask for the new format.
8. **New source: `res-contran-231-2007`.** Not in `sources.json`. Proposed: id `res-contran-231-2007`, title "Resolução CONTRAN 231/2007 (old plates, PNU)", Tier 1, where it is: `sources-2.md` line 047 (`license-plate`). Status: read.
9. **CONTRAN Res. 780/2019** is not used. The DOU link is dead (`sources-2.md` line 048). The catalog no longer cites it for `licensePlate`.
