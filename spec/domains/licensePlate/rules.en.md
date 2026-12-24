# Vehicle plate (`licensePlate`)

> Catalog (generated, do not edit): family `vehicles` · `licensePlate.convertToMercosul` (consensus, cited), `licensePlate.format` (consensus, read), `licensePlate.generate` (consensus, read), `licensePlate.getFormat` (consensus, read), `licensePlate.isValid` (consensus, read), `licensePlate.parse` (consensus, read)
>
> PT-BR is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.

## What it is

The vehicle identification plate (PIV) has 7 characters. There are two formats in use. The Mercosul format, `LLLNLNN` (three letters, one digit, one letter, two digits), is the one for plates issued under CONTRAN Resolution 969/2022, in force since 01/07/2022 (`res-contran-969-2022` art. 65; `dr-a10`). The old format, `LLLNNNN` (three letters and four digits), is still valid. The plate has no check digit. This document covers the shape, the display mask and the conversion. It does not say whether a plate exists or belongs to a vehicle.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `res-contran-969-2022` | CONTRAN Resolution 969/2022 (PIV) | 1 | Art. 2 §3 and §4; art. 57; art. 64 VI; art. 65; Annex I item 1.2 | read | Art. 2 §3 writes the old plate as `AAA-1111` and says replacement is not mandatory. Art. 57 lets old plates circulate until scrapped. Art. 2 §4 says the 2nd digit is replaced on conversion, "conforme padrão previsto no Anexo II" (the pattern set in Annex II). Annex I (format `LLLNLNN`, "combinação aleatória") and Annex II are not in the evidence text (Open points, item 7) |
| `res-contran-231-2007` | CONTRAN Resolution 231/2007 (legacy plates) | 1 | Art. 1 | read | Old format: 3 letters (from 26, repetition allowed) and 4 digits. Revoked by art. 64, VI, of Res. 969/2022; the old format stays valid under art. 2 §3 of 969 |
| `dr-a10` | Secondary research compilation (Dec 2026), A10 plates and VIN | 2 | Section A10 | read | Regex `LLLNLNN`, in-force date, map 0-9 to A-J in the 5th position (Tier 2, Annex II not seen) |

What the sources do **not** settle: Annex II (the conversion table) and Annex I (format and draw) were not extracted (item 7). The conversion map comes only from `dr-a10`. No source we have says that any letter is left out of plates (see Open points, item 2).

Not cited: CONTRAN Res. 780/2019. Its DOU link is dead, and its revocation by 969/2022 comes only from secondary sources (unconfirmed).

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `licensePlate.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |
| `licensePlate.format` | format | `(value: string) -> string` | none | `invalid_input` |
| `licensePlate.generate` | generate | `(options?) -> string` | `formatted: bool = false`; `plateFormat: enum<mercosul,legacy> = "mercosul"` (`"mercosul"` or `"legacy"`, names chosen by this library, no source names them) | `invalid_argument` (bad option only) |
| `licensePlate.getFormat` | inspect | `(value: string) -> record<LicensePlateFormat>` where `LicensePlateFormat = { format: string }` (`"mercosul"` or `"legacy"`) | none | `invalid_input` |
| `licensePlate.convertToMercosul` | convert | `(value: string) -> string` | none | `invalid_input` |
| `licensePlate.parse` | parse | `(value: string) -> string` | none | `invalid_input` (R14) |

## Normalisation

- C-NORM-1 to C-NORM-4 and C-NORM-8 apply.
- Separators (C-NORM-3): `-` and ASCII space, at any position (R2).
- Case (C-NORM-5, DEC-13): ASCII `a`-`z` are upper-cased as one global step, after separators are removed and before any other check. Other letters are invalid (R3).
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
| `licensePlate.R2` | Separators are `-` and space, at any position and any number of times. Any other character makes the value invalid | all | C-NORM-3; `res-contran-969-2022` Art. 2 §3 (spelling `AAA-1111`) | convention | - |
| `licensePlate.R3` | ASCII letters `a`-`z` are upper-cased before any other check, after separators are removed. A letter outside ASCII is a symbol, invalid by R2. `format` returns upper case | all | C-NORM-5, DEC-13 | convention | - |
| `licensePlate.R4` | Mercosul format `LLLNLNN`: positions 1-3 letters `A`-`Z`; position 4 digit; position 5 letter `A`-`Z`; positions 6-7 digits | isValid, format, getFormat, convertToMercosul, generate, parse | `dr-a10` A10 | consensus | read |
| `licensePlate.R5` | Old format `LLLNNNN`: positions 1-3 letters `A`-`Z`; positions 4-7 digits | isValid, format, getFormat, convertToMercosul, generate, parse | `res-contran-969-2022` Art. 2 §3; `res-contran-231-2007` Art. 1 (origin, revoked by art. 64 VI of 969) | official | read |
| `licensePlate.R6` | `isValid` is true if the value, after R1 to R3, matches R4 or R5. An old-format plate stays valid | isValid, parse | `res-contran-969-2022` Art. 2 §3 and art. 57 | official | read |
| `licensePlate.R7` | The plate has no check digit. No arithmetic on the digits enters `isValid` (C-SIG-2) | isValid, generate | `dr-a10` A10 ("ambos sem dígito verificador") | consensus | read |
| `licensePlate.R8` | `format` returns the mask of the format: old `AAA-1111`; Mercosul `AAA1A11`. It first checks R4 or R5; if that fails, `invalid_input`. The old mask comes from the spelling in Art. 2 §3. The Mercosul mask is this library's choice | format | `res-contran-969-2022` Art. 2 §3 (old); none for Mercosul | convention | - |
| `licensePlate.R9` | `getFormat` returns `{ format: "mercosul" }` or `{ format: "legacy" }` for a value that matches R4 or R5. Any other value: `invalid_input` (C-SIG-6). Return type: DEC-25 | getFormat | C-SIG (kind `inspect`) | convention | - |
| `licensePlate.R10` | `convertToMercosul` of an old-format plate (R5 after R1 to R3) returns the Mercosul form: position 5 (the 2nd digit) becomes a letter by the map 0→A, 1→B, 2→C, 3→D, 4→E, 5→F, 6→G, 7→H, 8→I, 9→J; the other positions stay | convertToMercosul | `dr-a10` A10 (Tier 2); `res-contran-969-2022` Art. 2 §4 (2nd digit replaced, "per Anexo II") | consensus | cited |
| `licensePlate.R11` | `convertToMercosul` of a Mercosul plate returns the canonical form, the plate unchanged (idempotent) | convertToMercosul | convention | convention | - |
| `licensePlate.R12` | `convertToMercosul` of a value outside R4 and R5: `invalid_input` | convertToMercosul | C-SIG (kind `convert`) | convention | - |
| `licensePlate.R13` | `generate` returns a plate that matches R4 (`plateFormat` default `"mercosul"`) or R5 (`plateFormat: "legacy"`). Each character is drawn uniformly from its class (letter or digit). Canonical form, unless `formatted: true` (R8 mask) | generate | Convention: uniform draw per class and default format. Annex I not read (item 7) | convention | - |
| `licensePlate.R14` | `parse` returns the canonical form (R1, upper case, no separator) of a value that is valid under R6. Any other value raises `invalid_input` (C-SIG-6). `parse` adds no mask | parse | R1-R3, R6; C-NORM-6 | convention | - |

Conversion map of R10 (position 5, complete; no default map):

| Digit in position 5 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|---|
| Letter in position 5 | A | B | C | D | E | F | G | H | I | J |

Worked example: `ABC1234`. Position 5 is `2`, which becomes `C`. Result: `ABC1C34`.

## Edge cases

- `""` and `"   "`: `isValid` false; `format`, `getFormat` and `convertToMercosul` raise `invalid_input` (R1). Convention.
- `"ABC-1234"`, `"ABC 1234"`, `" ABC1D23 "`: valid (R2). Convention.
- `"ABC/1234"` and `"ABC.1234"`: invalid (R2). Convention.
- `"abc1d23"`: valid, the same plate as `"ABC1D23"` (R3). Convention, DEC-13.
- `"ABC1DE3"` (letter in position 6) and `"AB1C234"` (digit in position 3): invalid (R4, R5).
- `"ABC123"` (6 characters) and `"ABC12345"` (8): invalid (R4, R5). No padding and no truncation (C-NORM-7).
- `"ABC1Ç23"` or `"ABC١D23"` (Arabic-Indic digit): invalid (C-NORM-4).
- `"ABC1234"` and `"ABC1D23"`: both valid (R6). The old plate stays valid.
- A value longer than 256 characters: `isValid` false without further work (C-NORM-8).
- Letter exclusion: none applied. No source we have excludes letters from plates. The ISO 3779 rule (no I, O or Q) is for the VIN and does not carry over to plates without a source (Open points, item 2).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `ABC1D23` | isValid | true | R4 | derived | computed from R4 |
| `ABC1234` | isValid | true | R5, R6 | derived | computed from R5 |
| `ABC-1234` | isValid | true | R2, R5 | convention | C-NORM-3 |
| `abc1d23` | isValid | true | R3, R4 | convention | C-NORM-5, DEC-13 |
| `abc1d23` | format | `ABC1D23` | R3, R8 | convention | C-NORM-5, DEC-13 |
| `ABC1DE3` | isValid | false | R4 | derived | position 6 must be a digit |
| `ABC12345` | isValid | false | R4, R5 | derived | 8 characters |
| `AB1C234` | isValid | false | R4, R5 | derived | position 3 must be a letter |
| `ABC1234` | format | `ABC-1234` | R8 | derived | old mask (Art. 2 §3) |
| `ABC1D23` | format | `ABC1D23` | R8 | convention | Mercosul mask is this library's choice |
| `ABC1D23` | getFormat | `{ format: "mercosul" }` | R9 | convention | return type (item 4) |
| `ABC1234` | getFormat | `{ format: "legacy" }` | R9 | convention | return type (item 4) |
| `ABC123` | getFormat | error `invalid_input` | R9 | convention | C-SIG-6 |
| `ABC1234` | convertToMercosul | `ABC1C34` | R10 | derived | map of R10 (`dr-a10`, cited) |
| `ABC1034` | convertToMercosul | `ABC1A34` | R10 | derived | 0 becomes A |
| `ABC1934` | convertToMercosul | `ABC1J34` | R10 | derived | 9 becomes J |
| `ABC-1234` | convertToMercosul | `ABC1C34` | R2, R10 | derived | normalised first |
| `ABC1D23` | convertToMercosul | `ABC1D23` | R11 | convention | idempotent |
| `ABC123` | convertToMercosul | error `invalid_input` | R12 | convention | C-SIG (kind convert) |
| `abc-1d23` | parse | `ABC1D23` | R2, R3, R14 | convention | C-NORM-6 |
| `ABC1234` | parse | `ABC1234` | R5, R14 | derived | old plate stays valid (R6) |
| `ABC1DE3` | parse | error `invalid_input` | R4, R5, R14 | derived | position 6 must be a digit |
| - | generate | 7 characters, `isValid` true, matches R4 | R13 | model | property (oracle) |
| `{plateFormat: "legacy"}` | generate | matches R5, `isValid` true | R13 | model | property |

Properties (conformance, C-SIG-3): for every valid `x`, `isValid(format(x))` is true and `format(x)` normalises to the same canonical form. For every old-format `x`, `convertToMercosul(x)` matches R4 and `isValid` is true.

## Open points

1. **Old plate in `isValid` (R6).** Res. 969/2022 keeps the old plate valid (Art. 1, Art. 2 §3), and this document accepts both formats. Open: should `isValid` accept the Mercosul format only? If so, R6 changes and `getFormat` of an old plate stops being a success.
2. **Letter exclusion.** Open: is any letter left out of plates? No source we have says so. Annex I says only "combinação aleatória". The VIN excludes I, O and Q under ISO 3779 (`res-contran-968-2022`, cited, not read); that does not carry over to plates without a source.
3. **Annex II (conversion).** Not extracted. R10 is `consensus` and `cited`: only `dr-a10` has the 0-to-J map. Open: should `convertToMercosul` ship now with `consensus`, or wait until Annex II of `res-contran-969-2022` is extracted?
4. **Return type of `getFormat` (resolved by DEC-25).** Open: should `getFormat` return the Record used here (`{ format }`), as the C-SIG convention for kind `inspect` asks and as `cpf.getInfo` does, or a plain string `"mercosul"` or `"legacy"`? The field name `format` is this library's choice.
5. **Generated plates.** Open: should a generated plate carry the "test data only" label? A generated plate can belong to a real vehicle. C-SIG-5 asks for that label on documents only. The default format and the `format` option are convention.
6. **Mercosul mask (R8).** Open: no source we have gives a display mask for the Mercosul format. `AAA1A11` is this library's choice until one does.
7. **Annex I is not in the evidence.** The text of `res-contran-969-2022` (13 pages, to art. 65 and the signatures) has no Annex I. Art. 63 says the annexes are on the SENATRAN site. Decided: R4 (format `LLLNLNN`) and R7 (no check digit) are `consensus`, with `dr-a10` (A10, Tier 2) as the only source. So `isValid`, `format`, `getFormat`, `generate` and `convertToMercosul` are `consensus`. Open: extract Annex I to bring R4 and R7 back to `official`.
8. **Value-based mask (R8).** Open: the Mercosul and old formats have different display masks (`AAA1A11` and `AAA-1111`), and the choice depends on the value's format, not on an argument or an option. The contract schema and the evaluators (`spec/tools/descriptor.py`, `tools/contract/interp.py`) pick a mask only by length, by an argument value, or by an option name. So the contract has no `format` cases for the old-format mask. Fixing this needs a schema change; the schema owner decides.
