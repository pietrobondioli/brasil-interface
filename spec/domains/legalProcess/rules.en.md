# CNJ unified process number (`legalProcess`)

> Catalog (generated, do not edit): family `legal-and-registries` · `legalProcess.format` (consensus, cited), `legalProcess.generate` (consensus, cited), `legalProcess.getInfo` (consensus, cited), `legalProcess.isValid` (consensus, cited), `legalProcess.parse` (consensus, cited)
>
> PT-BR is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.

## What it is

The CNJ unified process number (Número Único de Processos Judiciais) identifies one court case in the Brazilian judiciary. It has 20 digits in the layout `NNNNNNN-DD.AAAA.J.TR.OOOO`: a sequence number (7 digits), two check digits (DD), the year (4), the branch of the judiciary (J, 1 digit), the court code (TR, 2 digits) and the originating unit (OOOO, 4 digits). Res. CNJ 65/2008 sets the layout and the check digits (art. 1, §2).

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `res-cnj-65-2008` | Resolução CNJ 65/2008 | 1 | art. 1 §2; Anexo VIII | read | Module 97, base 10, ISO 7064, and the DD position are verified in the text. The exact formula and the segment table come from `dr-a19`. The annex examples fail the check: they are not vectors. |
| `dr-a19` | Secondary research compilation (Dec 2026), A19 CNJ process number | 2 | section A19 | read | Gives the formula, the segment table (J, TR, OOOO), the UF list for TR, and three example numbers (their sequence changed in this repo). Its segment table cites Tier 1 annexes (its references 122-128), which we have not checked. Its reference 17 has no URL. |
| `cnj-res-477-2022` | Resolução CNJ 477/2022 (amends Res. 65/2008) | 1 | ementa | read | Amends CNJ 65/2008 (ementa checked). No check-digit text read. |

What the sources do **not** settle: `dr-a19` also says Res. CNJ 223/2016 amends 65/2008. Neither amendment's text on §2 has been read, so "§2 unchanged" is unconfirmed (open point 6).

Wrong, do not use: the validation "== 117" in `dr-a19` (its paragraph on §2). A mod 97 result is at most 96, so the test is `== 1`. The annex examples (for example `0000100-15.2008.4.03.0000`) fail the check and must not be test vectors (DEC-64).

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `legalProcess.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |
| `legalProcess.format` | format | `(value: string) -> string` | none stated | `invalid_input` |
| `legalProcess.generate` | generate | `(options?) -> string` | `formatted: bool = false` | `invalid_argument` (bad option only) |
| `legalProcess.parse` | parse | `(value: string) -> string` | none stated | `invalid_input` (R10) |
| `legalProcess.getInfo` | inspect | `(value: string) -> Record` | none stated | `invalid_input` (R12), `invalid_check_digit` (R12). Record `{sequence, checkDigits, year, branch, court, unit}` (R11, DEC-312) |

## Normalisation

- C-NORM-1, C-NORM-2, C-NORM-4, C-NORM-7 and C-NORM-8 apply.
- Separators (C-NORM-3): `-`, `.` and ASCII space, at any position, any number of times.
- Alphabet: ASCII digits `0`-`9` only. No letters.
- Length: exactly 20 digits after normalisation. No padding. Leading zeros are significant.
- Canonical form (C-NORM-6): 20 digits in the order NNNNNNN DD AAAA J TR OOOO, for example `72443206920251000000`.
- Display mask: `NNNNNNN-DD.AAAA.J.TR.OOOO` (digit counts 7, 2, 4, 1, 2, 4).

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `legalProcess.R1` | After normalisation the value is exactly 20 ASCII digits, in the order NNNNNNN, DD, AAAA, J, TR, OOOO (7, 2, 4, 1, 2, 4 digits) | all | `res-cnj-65-2008` art. 1 (layout as quoted in `dr-a19`); C-NORM-1, C-NORM-4, C-NORM-7 | consensus | cited |
| `legalProcess.R2` | Separators are `-`, `.` and ASCII space, at any position. Any other character makes the value invalid. `/` is not a separator | all | C-NORM-3 | convention | - |
| `legalProcess.R3` | DD for generation. Steps: (1) write NNNNNNN, AAAA, J, TR, OOOO as digits in that order and append `00`. This 20-digit number is N. (2) r = N mod 97. (3) DD = 98 - r, written with two digits. | generate | `dr-a19` (formula, quoting art. 1 §2); module read in `res-cnj-65-2008` | consensus | cited |
| `legalProcess.R4` | Check. Steps: (1) normalise (R1, R2). (2) Write NNNNNNN, AAAA, J, TR, OOOO and DD in that order (DD last, 20 digits). (3) Compute the integer mod 97. (4) The value passes if the remainder is 1 (ISO 7064 MOD 97-10). | isValid | `res-cnj-65-2008` art. 1 §2 (module, read); `dr-a19` (order). The "== 117" in `dr-a19` is wrong | consensus | cited |
| `legalProcess.R5` | R4 is the same test as N x 100 + DD ≡ 1 (mod 97). Generation (R3) gives DD from 02 to 98 only. But for three remainders R4 also passes a second DD: r = 0 passes 01 (and 98), r = 1 passes 00 (and 97), r = 96 passes 99 (and 02). `isValid` accepts them: it applies the literal test (DEC-40). | isValid | derived from R3 and R4 (checked with python, see examples); DEC-40 | consensus | cited |
| `legalProcess.R6` | `isValid` checks the check digits only (R4). It does not check J, TR or OOOO against the segment table (R7). | isValid | `dr-a19` states only the mod 97 test; open point 1 | convention | - |
| `legalProcess.R7` | Segment table (reference data, not used by R4 or R8). J is the branch of the judiciary, TR the court code, OOOO the originating unit. The full table (J, TR and OOOO notes, and the TR-to-UF map) is in `spec/domains/legalProcess/rules.en.md`, under 'Segment table (R7)'. | none yet | `dr-a19` (Tier 2, quoting Res. annexes; J = 7 incomplete) | consensus | cited |
| `legalProcess.R8` | `format` returns the mask `NNNNNNN-DD.AAAA.J.TR.OOOO` for a value that passes R1 and R2. It does not run R4 (C-SIG-2). | format | C-SIG-2; `dr-a19` (mask) | consensus | cited |
| `legalProcess.R9` | `generate` returns a 20-digit value that passes R1, R3 and R4. It is canonical unless `formatted: true`, then it uses the mask (R8). The fields NNNNNNN, AAAA, J, TR and OOOO are decimal digits drawn at random, each digit with the same chance; the generator does not look up the segment table (open point 3). DD comes from R3. Test data only: a generated number may match a real case. | generate | C-SIG-5 | convention | - |
| `legalProcess.R10` | `parse` returns the canonical form (C-NORM-6): the 20 digits of NNNNNNN, DD, AAAA, J, TR, OOOO, with no separators, when R1 and R2 hold. It does not run R4 (C-SIG-2). Otherwise `invalid_input` | parse | C-SIG-2, C-NORM-6; R1, R2 | convention | - |
| `legalProcess.R11` | `getInfo` returns `{sequence, checkDigits, year, branch, court, unit}`, all text: the parts of the canonical form in the order of R1 (7, 2, 4, 1, 2, 4 digits), leading zeros kept. The field names are ours (DEC-312). It reads the layout only: it looks up no segment and no court (R13) | getInfo | `res-cnj-65-2008` art. 1 §2 (layout, read); DEC-312 | convention | - |
| `legalProcess.R12` | `getInfo` raises `invalid_input` when R1 or R2 fails. When R1 and R2 hold and R4 fails, it raises `invalid_check_digit` (C-SIG-6: inspect functions need a valid value) | getInfo | C-SIG-6, C-ERR-1; R4 | convention | - |
| `legalProcess.R13` | `parse` and `getInfo` do not decide whether J, TR or OOOO exist (open point 1). A value whose segment is not in the R7 table still passes R10 and R11 when R4 holds | parse, getInfo | open point 1; R6 | convention | - |

Remainder map for R3 (full map, 97 values, no default). Read r in the first column plus the column offset:

| r | +0 | +1 | +2 | +3 | +4 | +5 | +6 | +7 | +8 | +9 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 98 | 97 | 96 | 95 | 94 | 93 | 92 | 91 | 90 | 89 |
| 10 | 88 | 87 | 86 | 85 | 84 | 83 | 82 | 81 | 80 | 79 |
| 20 | 78 | 77 | 76 | 75 | 74 | 73 | 72 | 71 | 70 | 69 |
| 30 | 68 | 67 | 66 | 65 | 64 | 63 | 62 | 61 | 60 | 59 |
| 40 | 58 | 57 | 56 | 55 | 54 | 53 | 52 | 51 | 50 | 49 |
| 50 | 48 | 47 | 46 | 45 | 44 | 43 | 42 | 41 | 40 | 39 |
| 60 | 38 | 37 | 36 | 35 | 34 | 33 | 32 | 31 | 30 | 29 |
| 70 | 28 | 27 | 26 | 25 | 24 | 23 | 22 | 21 | 20 | 19 |
| 80 | 18 | 17 | 16 | 15 | 14 | 13 | 12 | 11 | 10 | 09 |
| 90 | 08 | 07 | 06 | 05 | 04 | 03 | 02 | - | - | - |

Worked example (R3 and R4, `7244320-69.2025.1.00.0000`):

1. Base N = `7244320` `2025` `1` `00` `0000` `00` = `72443202025100000000` (20 digits).
2. r = N mod 97 = 29.
3. DD = 98 - 29 = 69. This is the DD of this number.
4. Check (R4): `7244320` `2025` `1` `00` `0000` `69` = `72443202025100000069`. Its mod 97 is 1: valid.

Segment table (R7). The TR column is the code for each J. Reference data only until open point 1 is decided.

| J | Branch | TR (court code) | OOOO (originating unit) |
|---|---|---|---|
| 1 | STF | 00 | 0000 (originary cases) |
| 2 | CNJ | 00 | 0000 |
| 3 | STJ | 00 | 0000 |
| 4 | Justiça Federal | 90 (CJF), 01-06 (TRF1 to TRF6) | judicial subsections; 0000 at the TRF |
| 5 | Justiça do Trabalho | 00 (TST), 90 (CSJT), 01-24 (TRT1 to TRT24) | labour courts; 0000 at the TRT/TST |
| 6 | Justiça Eleitoral | 00 (TSE), 01-27 (TREs, one per UF) | electoral zones; 0000 at the TRE/TSE |
| 7 | Justiça Militar da União | 00 (STM) and military circuit codes (Anexo V not fully extracted) | military audit offices; 0000 at the STM. Codes unconfirmed |
| 8 | Justiça Estadual, do DF e Territórios | 01-27 (TJs, one per UF) | forums; 0000 at the TJ |
| 9 | Justiça Militar Estadual | code of the state's TJM (for example 21 for RS, TJM-RS) | state military audit offices |

TR map for J = 6, 8 and 9, as listed in `dr-a19` (order not confirmed, open point 4):

| TR | UF | TR | UF | TR | UF |
|---|---|---|---|---|---|
| 01 | AC | 10 | MA | 19 | RJ |
| 02 | AL | 11 | MT | 20 | RN |
| 03 | AP | 12 | MS | 21 | RS |
| 04 | AM | 13 | MG | 22 | RO |
| 05 | BA | 14 | PA | 23 | RR |
| 06 | CE | 15 | PB | 24 | SC |
| 07 | DF | 16 | PR | 25 | SE |
| 08 | ES | 17 | PE | 26 | SP |
| 09 | GO | 18 | PI | 27 | TO |

## Edge cases

- `""` and `"   "`: `isValid` false; `format` raises `invalid_input` (R1). Convention.
- `"7244320-69.2025.1.00.0000"`, `"72443206920251000000"` and ` 7244320-69.2025.1.00.0000 ` all normalise to the same value (R2). Convention.
- `"7244320/69.2025.1.00.0000"`: `/` is not a separator, so invalid (R2). Convention.
- 19 digits (`"7244320-69.2025.1.00.000"`) or 21 digits: invalid (R1). No padding (C-NORM-7).
- Any letter, or a fullwidth or Arabic-Indic digit: invalid (R1, C-NORM-4).
- Leading zeros count: `0000100-...` is not `100-...` (C-NORM-1).
- DD `00` is invalid unless the base has r = 1 (R4, R5). Example `7244320-00.2025.1.00.0000`, where r = 29.
- DD `01` on a base with r = 0: valid (R5, DEC-40). Example `1000046-01.2025.8.26.0000`.
- DD `99` on a base with r = 96: valid (R5, DEC-40).
- The annex example `0000100-15.2008.4.03.0000`: invalid. The DD it should have is 52. It is a must-fail canary (DEC-64), not a positive vector.
- Segment values such as J = 0 or a TR outside the table: `isValid` ignores them (R6) if the DD is right. Open point 1.
- A value longer than 256 characters: `isValid` false without further work (C-NORM-8).

## Examples

All values were checked by running the R3 and R4 steps (mod 97) in Python.

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `7244320-69.2025.1.00.0000` | isValid | true | R1, R2, R4 | derived | From the STF number of `dr-a19` (ADI 7898), sequence changed here, check digits kept. Canonical `72443206920251000000` |
| `7654321-75.2026.4.03.0001` | isValid | true | R1, R2, R4 | derived | Invented number. DD computed with R4. Canonical `76543217520264030001` |
| `8676168-34.2008.9.21.0000` | isValid | true | R1, R2, R4 | derived | From the br-validators golden vector, via `dr-a19` (its reference 17), sequence changed here, check digits kept. Canonical `86761683420089210000` |
| `0000100-52.2008.4.03.0000` | isValid | true | R3, R4 | derived | Annex number with the DD `dr-a19` gives (52). Canonical `00001005220084030000` |
| `0000100-15.2008.4.03.0000` | isValid | false | R4 | official | Printed in the Res. 65/2008 annexes (`dr-a19` says Anexos I to VII). Must-fail canary only (DEC-64) |
| `7244320-00.2025.1.00.0000` | isValid | false | R4, R5 | derived | DD 00 fails: this base has r = 29, and 00 passes only for r = 1 |
| `1000046-98.2025.8.26.0000` | isValid | true | R3, R4 | derived | Base with r = 0: generated DD is 98 |
| `1000046-01.2025.8.26.0000` | isValid | true | R4, R5 | derived | Same base, DD 01 also passes R4 (DEC-40) |
| `72443206920251000000` | format | `7244320-69.2025.1.00.0000` | R8 | derived | Mask |
| `00001001520084030000` | format | `0000100-15.2008.4.03.0000` | R8 | derived | Format does not run R4: the output is the mask of an invalid number |
| `7244320-69.2025.1.00.000` (19 digits) | format | error `invalid_input` | R1 | convention | C-NORM-7 |
| `7244320/69.2025.1.00.0000` | format | error `invalid_input` | R2 | convention | C-NORM-3 |
| no options | generate | 20 digits, canonical, `isValid` true | R3, R4, R9 | model | Property (oracle) |
| `{formatted: true}` | generate | matches `^\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}$`, `isValid` true | R8, R9 | model | Property (oracle) |
| `1000046-01.2025.8.26.0000` | parse | `10000460120258260000` | R10 | derived | canonical form |
| `1000046-01.2025.8.26.0000` | getInfo | `{sequence: "1000046", checkDigits: "01", year: "2025", branch: "8", court: "26", unit: "0000"}` | R11 | derived | R4 passes with DD 01 (open point 2) |
| `00000000000000000000` | getInfo | error `invalid_check_digit` | R12 | derived | N mod 97 is 0, not 1 |
| `7244320-69.2025.1.00.000` (19 digits) | parse | error `invalid_input` | R10 | convention | C-NORM-7 |

Round trip (C-SIG-3, when `parse` is documented): for every `x` where `parse(x)` succeeds, `parse(format(parse(x))) == parse(x)` and `isValid(x) == isValid(format(parse(x)))`.

## Open points

1. **Segment checks in `isValid`.** `dr-a19` gives a segment table headed "Códigos TR Válidos", but the only validation test stated in any source is the mod 97 test. Today `isValid` checks the check digits only (R6). Open: should `isValid` also check J (1 to 9), TR per J and OOOO per J? If yes, the examples and the TR table become normative, and J = 0 becomes invalid. `getInfo` returns the parts only (R11), so it does not wait for this answer.
2. **Two DD values pass for r = 0, 1 and 96 (R5).** Generation never gives 00, 01 or 99. Decided by DEC-40: `isValid` applies the literal test and accepts them. Example: `1000046-01.2025.8.26.0000` is `true`.
3. **How `generate` picks NNNNNNN, AAAA, J, TR and OOOO.** Open: how should `generate` pick them? Random digits can give segments that do not exist. Fixed or table-valid values give plausible numbers. Until then only R4 is promised.
4. **TR order for J = 6, 8 and 9.** `dr-a19` calls the order "ordem alfabética UF", but its list (AC, AL, AP, AM, ...) is not a UF-code sort. It matches a full-name sort except SE and SP are swapped (SE is 25, SP is 26). Open: what order does the Res. 65/2008 annex give? Use that order, not this list, for any TR lookup.
5. **J = 7 (Justiça Militar da União).** Anexo V was not fully extracted from `dr-a19`. The military circuit codes are unknown.
6. **Amendments.** `dr-a19` says Res. CNJ 223/2016 amends 65/2008. `cnj-res-477-2022` also amends it. Neither text on §2 has been read. Open: is §2 unchanged, and is 477/2022 the only amendment in force?
7. **Example numbers.** Rows 131 and 133 come from `dr-a19` (ADI 7898 and the br-validators vector). Their sequence was changed here, so their check digits and results hold, but they are not the published numbers. Check the published numbers at source before using them as evidence.
8. **Annex location.** `dr-a19` puts the example numbers in Anexos I to VII and the algorithm in Anexo VIII. Confirm both when the Res. text is read.
