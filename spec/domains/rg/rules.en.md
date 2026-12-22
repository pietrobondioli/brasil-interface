# RG (`rg`)

> Catalog (generated, do not edit): family `check-digit-documents` · `rg.format` (consensus, cited, no contract yet), `rg.generate` (consensus, cited, no contract yet), `rg.isValid` (consensus, cited, no contract yet), `rg.parse` (consensus, cited, no contract yet)
>
> PT-BR is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.

## What it is

The RG (Registro Geral) is the identity card number that each state security agency (SSP, IGP, IIRGD, IFP and others) issues. There is no federal RG format: each UF defined its own. The national identity card (CIN, Decreto 10.977/2022) uses the CPF as its number, not the RG, so an RG is not a CIN and the CPF rules (`cpf`) apply to a CIN. This domain covers the state RG numbers that have a shape or a check digit in the sources we have: SP, RJ and MG. Every other UF is format only (DEC-56).

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `decreto-10977-2022` | Decreto 10.977/2022 (CIN) | 1 | CIN number (art. on the number of the identity card) | cited | The CIN uses the CPF as its national number ("inscrição no Cadastro de Pessoas Físicas - CPF como registro geral nacional"). Only the scope is taken from it. The text was read in part |
| `dr-a5` | Secondary research compilation (Dec 2026), section A5 (RG and CIN) | 2 | Section A5 | read | Gives the SP, RJ and MG algorithms, with one verified example each, and the shape of the other UFs. Tier 2 consensus. Checked for internal consistency, not as an authority. The statements about other UFs are not adopted (open point 3) |

What the sources do **not** settle: no state law or instruction for SP, RJ or MG was read, so no rule here has the `official` label. The check digits are the Tier 2 consensus in `dr-a5` (DEC-56). No real RG document was used as a test vector (the catalog note).

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `rg.isValid` | predicate | `(value: string, uf: string, options?) -> bool` | `checkDigit: bool = true` | `invalid_argument` (unknown UF or bad option), `unsupported` (`checkDigit` true for a UF without a rule, R9) |
| `rg.format` | format | `(value: string, uf: string) -> string` | none | `invalid_input`, `invalid_argument` (unknown UF) |
| `rg.parse` | parse | `(value: string, uf: string) -> string` | none | `invalid_input`, `invalid_argument` (unknown UF) |
| `rg.generate` | generate | `(options?) -> string` | `uf: string` (absent means a random UF among SP, RJ and MG), `formatted: bool = false` | `invalid_argument` (unknown UF or bad option), `unsupported` (a UF other than SP, RJ or MG) |

`uf` is a required argument of the three value functions, because the shape and the check digit depend on the UF (C-SIG-9). It is an option of `generate` only, because `generate` can pick a UF itself.

## Normalisation

- C-NORM-1, C-NORM-2, C-NORM-4, C-NORM-5 and C-NORM-6 apply to the value.
- UF: two ASCII letters, trimmed, case-insensitive (C-NORM-9). The 27 codes are the ones in C-NORM-9.
- Separators (C-NORM-3): `.`, `-` and ASCII space, at any position. `/` is not a separator.
- Case (C-NORM-5): ASCII letters fold to upper case. This makes `x` in an SP check position valid, and `m` in an MG value the `M` prefix.
- Alphabet: ASCII digits. The SP check position may also be `X`. For other UFs (R8) ASCII letters and digits.
- Canonical form: SP, 9 characters (`120300011`); RJ, 8 characters (`27998111`); MG, `M` followed by 8 digits (`M27998111`), with the `M` added when the input has none; other UFs, the normalised value.
- Display masks: SP `dd.ddd.ddd-d`; RJ `d.ddd.ddd-d`; MG none (the canonical form is shown); other UFs none.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `rg.R1` | Normalisation as above. The UF is trimmed and folded; the value folds separators and case | all | C-NORM-2, C-NORM-3, C-NORM-5, C-NORM-9 | convention | n/a |
| `rg.R2` | SP shape: eight digits and one check character, a digit 0-9 or `X`. Nine characters. Only the last character may be `X`. Mask `dd.ddd.ddd-d` | format, parse, isValid (uf SP) | `dr-a5` (A5, SP) | consensus | cited |
| `rg.R3` | SP check: weights 2,3,4,5,6,7,8,9 on the eight digits; s = Σ; r = s mod 11; check = 11 − r, with 11 giving `0` and 10 giving `X` (remainder map below). The check character must equal it | isValid, generate (uf SP) | `dr-a5` (A5, SP) | consensus | cited |
| `rg.R4` | RJ shape: seven digits and one check digit 0-9. Eight digits. Mask `d.ddd.ddd-d` | format, parse, isValid (uf RJ) | `dr-a5` (A5, RJ) | consensus | cited |
| `rg.R5` | RJ check: weights 2,1,2,1,2,1,2 from the right on the seven digits. Each product p is p if p < 10, else the sum of its two digits; s = Σ; dv = (10 − (s mod 10)) mod 10 | isValid, generate (uf RJ) | `dr-a5` (A5, RJ) | consensus | cited |
| `rg.R6` | MG shape: an optional `M`, then eight digits (seven digits and one check digit). Canonical form `M` and eight digits, with no separators | format, parse, isValid (uf MG) | `dr-a5` (A5, MG) | consensus | cited |
| `rg.R7` | MG check: the same as R5, on the seven digits that follow the optional `M` | isValid, generate (uf MG) | `dr-a5` (A5, MG) | consensus | cited |
| `rg.R8` | Other UFs, format only (DEC-56): after R1 the value is non-empty and holds only ASCII letters and digits. No mask and no length rule (open point 3). `format` and `parse` return the normalised value | format, parse, isValid (other UFs, `checkDigit` false) | DEC-56; C-SIG-2 | convention | n/a |
| `rg.R9` | Check digit for other UFs: `isValid` with `checkDigit` true raises `unsupported` for that UF, whatever the value. With `checkDigit` false, R8 applies | isValid (other UFs) | DEC-56; DEC-70 | convention | n/a |
| `rg.R10` | `generate` without `uf` picks SP, RJ or MG at random. The result satisfies R2-R3, R4-R5 or R6-R7, and is canonical unless `formatted` is true. `uf` of another UF raises `unsupported`. Test data only: a generated value can belong to a real person | generate | C-SIG-5, C-SIG-9, DEC-56 | convention | n/a |

Remainder map for R3 (no default is assumed):

| r = s mod 11 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| check | 0 | X | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 |

Worked examples:

- R3, `12.030.001-1`: 1·2 + 2·3 + 0·4 + 3·5 + 0·6 + 0·7 + 0·8 + 1·9 = 32. r = 32 mod 11 = 10. check = 1. Matches.
- R5, `2.799.811-1`: from the right, digits 1,1,8,9,9,7,2 with weights 2,1,2,1,2,1,2 give products 2, 1, 16, 9, 18, 7, 4. Two-digit products are added (16 → 7, 18 → 9). s = 2+1+7+9+9+7+4 = 39. dv = (10 − 9) mod 10 = 1. Matches.

## Edge cases

- `""` and `"   "` with a valid UF: `isValid` false; `format` and `parse` raise `invalid_input`. Convention.
- `"12.030.001-1"`, `"120300011"`, `"12030001-1"`, `" 12.030.001-1 "` with uf `SP`: all valid (R1, R2, R3).
- `"24.598.981-x"` with uf `SP`: valid. The lower-case `x` folds to `X` (R1), and `X` is a valid check (r = 1).
- `"24.598.981-1"` with uf `SP`: wrong check. `isValid` false (R3). `format` still returns `24.598.981-1` (R2), shape only.
- `"24.598.98X-1"` with uf `SP`: `X` in a digit position. `isValid` false (R2). `format` raises `invalid_input`.
- `"12.345.678-2"`, `"11.111.111-0"`, `"24.598.973-0"`, `"24.598.981-X"`: valid. They cover check values 2, 0, 0 and X (R3).
- `"2.799.811-1"` and `"1.234.567-4"` with uf `RJ`: valid. `"2.799.811-2"`: invalid (R5).
- `"M27998111"`, `"m27998111"` and `"27998111"` with uf `MG`: valid. `parse` returns `M27998111` for all three (R6). `"M2799811"` (seven digits): invalid shape (R6).
- `"1234567890"` with uf `RS`: `format` returns `1234567890` (R8). `isValid` with `checkDigit` false is `true`. `isValid` with the default `checkDigit` true raises `unsupported` (R9).
- uf `" sp "`: trimmed and folded to `SP` (C-NORM-9). uf `"XX"`: unknown, `invalid_argument` for every function.
- A CPF given as the value with uf `SP` (11 digits): invalid, because an SP value has nine characters (R2). A CIN number is a CPF and must be checked with `cpf`.
- `generate` with `uf` `RS`: `unsupported`. `generate` with `uf` `sp` and `formatted` true: a value matching `^\d{2}\.\d{3}\.\d{3}-[\dX]$` with `isValid` true (R10).
- A value longer than 256 characters: `isValid` false without further work (C-NORM-8).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `12.030.001-1` (SP) | isValid | true | R2, R3 | secondary | `dr-a5` (A5, s = 32, check 1) |
| `24.598.973-0` (SP) | isValid | true | R3 (r = 0) | secondary | `dr-a5` (A5, s = 275, check 0) |
| `24.598.981-X` (SP) | isValid | true | R3 (r = 1, check X) | secondary | `dr-a5` (A5, check X) |
| `12.345.678-2` (SP) | isValid | true | R3 (r = 9) | derived | computed from R3 |
| `24.598.981-1` (SP) | isValid | false | R3 | derived | expected check X |
| `2.799.811-1` (RJ) | isValid | true | R4, R5 | secondary | `dr-a5` (A5, s = 39, dv 1) |
| `1.234.567-4` (RJ) | isValid | true | R5 | derived | computed from R5 |
| `2.799.811-2` (RJ) | isValid | false | R5 | derived | expected 1 |
| `M27998111` (MG) | isValid | true | R6, R7 | secondary | `dr-a5` (A5, MG example) |
| `M2799811` (MG) | isValid | false | R6 | convention | shape |
| `1234567890` (RS) | format | `1234567890` | R8 | convention | format only (DEC-56) |
| `1234567890` (RS) | isValid, `checkDigit` false | true | R8 | convention | format only (DEC-56) |
| `1234567890` (RS) | isValid, default | `unsupported` | R9 | convention | DEC-56, DEC-70 |
| `12.030.001-1` (SP) | parse | `120300011` | R2 | convention | C-NORM-6 |
| `27998111` (MG) | parse | `M27998111` | R6 | convention | C-NORM-6 |
| `{formatted: true}` (uf SP) | generate | matches `^\d{2}\.\d{3}\.\d{3}-[\dX]$`, `isValid` true | R3, R10 | model | property |

Round-trip properties (C-SIG-3): for every `x` with `parse(x, uf)` ok, `parse(format(x, uf), uf) == parse(x, uf)` and `isValid(format(x, uf), uf) == isValid(x, uf)`.

## Open points

1. **CIN is a CPF.** A CIN number is the CPF (Decreto 10.977/2022). Validate it with `cpf`. `rg` does not cover the CIN, and no rule here applies to a CIN.
2. **Default of `checkDigit` (DEC-101).** The docs apply `checkDigit` default true, so `isValid` for an other UF raises `unsupported` unless the caller passes `checkDigit: false`. The catalog hold says "format-only check; option checkDigit raises unsupported", which reads the same way. The alternative is default false, which would skip the check digit for SP, RJ and MG unless asked. Pietro to decide.
3. **Lengths of other UFs.** `dr-a5` gives lengths for RS (10), PR (8), BA (10), AC (6), AL and DF (7), and says the rest are "typically up to 9". None is adopted here. Adopting any of them needs its own DEC and the law of that UF read. R8 has no length rule until then.
4. **No Tier 1 text.** The SP, RJ and MG rules rest on `dr-a5`. The state laws (IIRGD, IFP and Detran-RJ, PCMG) are not read, so the `official` label is not claimed.
5. **No real RG vector.** The catalog says so. The examples above are from `dr-a5` or derived by our computation, not from a document.
