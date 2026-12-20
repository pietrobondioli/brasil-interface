# CNJ unified process number (`legalProcess`)

> Provenance: **official** · Source status: **read** · Family: `legal-and-registries` · Catalog: `legalProcess.isValid`, `legalProcess.format`, `legalProcess.generate` (behaviour doc now); `legalProcess.parse`, `legalProcess.getInfo` (later phase) · Status: ship (D17)
>
> PT-BR is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.

## What it is

The CNJ unified process number (Número Único de Processos Judiciais) identifies one court case in the Brazilian judiciary. It has 20 digits in the layout `NNNNNNN-DD.AAAA.J.TR.OOOO`: a sequence number (7 digits), two check digits (DD), the year (4), the branch of the judiciary (J, 1 digit), the court code (TR, 2 digits) and the originating unit (OOOO, 4 digits). Res. CNJ 65/2008 sets the layout and the check digits (art. 1, §2).

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `res-cnj-65-2008` | Resolução CNJ 65/2008 | 1 | art. 1 §2; Anexo VIII | read | Module 97, base 10, ISO 7064, and the DD position are verified in the text (sources-5 #056). The exact formula and the segment table come from `dr-a19`. The annex examples fail the check: they are not vectors. |
| `dr-a19` | Deep research, section A19 | 2 | `deep-research.txt` lines 543-601 | read | Gives the formula, the segment table (J, TR, OOOO), the UF list for TR, and three real numbers. Its segment table cites Tier 1 annexes (refs 122-128), which we have not checked. Its reference 17 is `unknown_url`. |
| `cnj-res-477-2022` (proposed) | Resolução CNJ 477/2022 | 1 | sources-5 #057 | read | Amends CNJ 65/2008 (ementa verified). No check-digit text read. Not in `sources.json`: add it. |

What the sources do **not** settle: `dr-a19` also says Res. CNJ 223/2016 amends 65/2008. Neither amendment's text on §2 has been read, so "§2 unchanged" is unconfirmed (open point 6).

Wrong, do not use: the validation "== 117" in `dr-a19` (A19, the §2 paragraph). A mod 97 result is at most 96, so the test is `== 1` (summary item 8). The annex examples (for example `0000100-15.2008.4.03.0000`) fail the check and must not be test vectors (D17).

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `legalProcess.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |
| `legalProcess.format` | format | `(value: string) -> string` | none stated | `invalid_input` |
| `legalProcess.generate` | generate | `(options?) -> string` | `formatted: bool = false` | none |
| `legalProcess.parse` | parse | `(value: string) -> string` | none stated | `invalid_input`. Behaviour doc: later phase |
| `legalProcess.getInfo` | inspect | `(value: string) -> Record` | none stated | `invalid_input`, `invalid_check_digit`. Behaviour doc: later phase. Fields not stated in any report (open point 1) |

## Normalisation

- C-NORM-1, C-NORM-2, C-NORM-4, C-NORM-7 and C-NORM-8 apply.
- Separators (C-NORM-3): `-`, `.` and ASCII space, at any position, any number of times.
- Alphabet: ASCII digits `0`-`9` only. No letters.
- Length: exactly 20 digits after normalisation. No padding. Leading zeros are significant.
- Canonical form (C-NORM-6): 20 digits in the order NNNNNNN DD AAAA J TR OOOO, for example `01223866920251000000`.
- Display mask: `NNNNNNN-DD.AAAA.J.TR.OOOO` (digit counts 7, 2, 4, 1, 2, 4).

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `legalProcess.R1` | After normalisation the value is exactly 20 ASCII digits, in the order NNNNNNN, DD, AAAA, J, TR, OOOO (7, 2, 4, 1, 2, 4 digits) | all | `res-cnj-65-2008` art. 1 (layout as quoted in `dr-a19`); C-NORM-1, C-NORM-4, C-NORM-7 | official | report |
| `legalProcess.R2` | Separators are `-`, `.` and ASCII space, at any position. Any other character makes the value invalid. `/` is not a separator | all | C-NORM-3 | convention | - |
| `legalProcess.R3` | DD for generation. Steps: (1) write NNNNNNN, AAAA, J, TR, OOOO as digits in that order and append `00`. This 20-digit number is N. (2) r = N mod 97. (3) DD = 98 - r, written with two digits. The table below is the full map. | generate | `dr-a19` (formula, quoting art. 1 §2); module read in `res-cnj-65-2008` | official | report |
| `legalProcess.R4` | Check. Steps: (1) normalise (R1, R2). (2) Write NNNNNNN, AAAA, J, TR, OOOO and DD in that order (DD last, 20 digits). (3) Compute the integer mod 97. (4) The value passes if the remainder is **1** (ISO 7064 MOD 97-10). | isValid | `res-cnj-65-2008` art. 1 §2 (module, read); `dr-a19` (order). The "== 117" in `dr-a19` is wrong | official | report |
| `legalProcess.R5` | R4 is the same test as N x 100 + DD ≡ 1 (mod 97). Generation (R3) gives DD from 02 to 98 only. But for three remainders R4 also passes a second DD: r = 0 passes 01 (and 98), r = 1 passes 00 (and 97), r = 96 passes 99 (and 02). Whether `isValid` must reject these is open (open point 2). | isValid | derived from R3 and R4 (checked with python, see examples) | official | report |
| `legalProcess.R6` | `isValid` checks the check digits only (R4). It does not check J, TR or OOOO against the segment table (R7). | isValid | `dr-a19` states only the mod 97 test; open point 1 | convention | - |
| `legalProcess.R7` | Segment table (reference data, not used by R4 or R8). J is the branch of the judiciary, TR the court code, OOOO the originating unit. Table below. | none yet | `dr-a19` (Tier 2, quoting Res. annexes; J = 7 incomplete) | consensus | report |
| `legalProcess.R8` | `format` returns the mask `NNNNNNN-DD.AAAA.J.TR.OOOO` for a value that passes R1 and R2. It does not run R4 (C-SIG-2). | format | C-SIG-2; `dr-a19` (mask) | official | report |
| `legalProcess.R9` | `generate` returns a 20-digit value that passes R1, R3 and R4. It is canonical unless `formatted: true`, then it uses the mask (R8). The fields NNNNNNN, AAAA, J, TR, OOOO are chosen by a rule not yet decided (open point 3). Test data only: a generated number may match a real case. | generate | C-SIG-5 | convention | - |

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

Worked example (R3 and R4, `0122386-69.2025.1.00.0000`):

1. Base N = `0122386` `2025` `1` `00` `0000` `00` = `01223862025100000000` (20 digits).
2. r = N mod 97 = 29.
3. DD = 98 - 29 = 69. This is the DD of the real number.
4. Check (R4): `0122386` `2025` `1` `00` `0000` `69` = `01223862025100000069`. Its mod 97 is 1: valid.

Segment table (R7). The TR column is the code for each J. Reference data only until open point 1 is decided.

| J | Branch | TR (court code) | OOOO (originating unit) |
|---|---|---|---|
| 1 | STF | 00 | 0000 (originary cases) |
| 2 | CNJ | 00 | 0000 |
| 3 | STJ | 00 | 0000 |
| 4 | Justiça Federal | 00 (CJF), 01-06 (TRF1 to TRF6) | judicial subsections; 0000 at the TRF |
| 5 | Justiça do Trabalho | 00 (TST/CSJT), 01-24 (TRT1 to TRT24) | labour courts; 0000 at the TRT/TST |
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
- `"0122386-69.2025.1.00.0000"`, `"01223866920251000000"` and ` 0122386-69.2025.1.00.0000 ` all normalise to the same value (R2). Convention.
- `"0122386/69.2025.1.00.0000"`: `/` is not a separator, so invalid (R2). Convention.
- 19 digits (`"0122386-69.2025.1.00.000"`) or 21 digits: invalid (R1). No padding (C-NORM-7).
- Any letter, or a fullwidth or Arabic-Indic digit: invalid (R1, C-NORM-4).
- Leading zeros count: `0000100-...` is not `100-...` (C-NORM-1).
- DD `00` is invalid unless the base has r = 1 (R4, R5). Example `0122386-00.2025.1.00.0000`, where r = 29.
- DD `01` on a base with r = 0: valid under R4 as written (R5). Example `1000046-01.2025.8.26.0000`. Open point 2.
- DD `99` on a base with r = 96: valid under R4 as written (R5). Open point 2.
- The annex example `0000100-15.2008.4.03.0000`: invalid. The DD it should have is 52. It is a must-fail canary (D17), not a positive vector.
- Segment values such as J = 0 or a TR outside the table: `isValid` ignores them (R6) if the DD is right. Open point 1.
- A value longer than 256 characters: `isValid` false without further work (C-NORM-8).

## Examples

All values were checked with `python3 -I` (`/tmp/p2build/legal/cnj_check.py`, `cnj_edge.py`).

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `0122386-69.2025.1.00.0000` | isValid | true | R1, R2, R4 | secondary | Real STF number (ADI 7898), `dr-a19`. Not checked at source. Canonical `01223866920251000000` |
| `5001972-51.2026.4.03.6316` | isValid | true | R1, R2, R4 | secondary | Real TRF3 process, `dr-a19`. Not checked at source. Canonical `50019725120264036316` |
| `0000100-34.2008.9.21.0000` | isValid | true | R1, R2, R4 | secondary | br-validators golden vector, via `dr-a19` (ref 17, `unknown_url`). Canonical `00001003420089210000` |
| `0000100-52.2008.4.03.0000` | isValid | true | R3, R4 | derived | Annex number with the DD the report gives (52). Canonical `00001005220084030000` |
| `0000100-15.2008.4.03.0000` | isValid | false | R4 | official | Printed in the Res. 65/2008 annexes (`dr-a19` says Anexos I to VII). Must-fail canary only (D17) |
| `0122386-00.2025.1.00.0000` | isValid | false | R4, R5 | derived | DD 00 fails: this base has r = 29, and 00 passes only for r = 1 |
| `1000046-98.2025.8.26.0000` | isValid | true | R3, R4 | derived | Base with r = 0: generated DD is 98 |
| `1000046-01.2025.8.26.0000` | isValid | true | R4, R5 | derived | Same base, DD 01 also passes R4. Open point 2 |
| `01223866920251000000` | format | `0122386-69.2025.1.00.0000` | R8 | derived | Mask |
| `00001001520084030000` | format | `0000100-15.2008.4.03.0000` | R8 | derived | Format does not run R4: the output is the mask of an invalid number |
| `0122386-69.2025.1.00.000` (19 digits) | format | error `invalid_input` | R1 | convention | C-NORM-7 |
| `0122386/69.2025.1.00.0000` | format | error `invalid_input` | R2 | convention | C-NORM-3 |
| no options | generate | 20 digits, canonical, `isValid` true | R3, R4, R9 | model | Property (oracle) |
| `{formatted: true}` | generate | matches `^\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}$`, `isValid` true | R8, R9 | model | Property (oracle) |

Round trip (C-SIG-3, when `parse` is documented): for every `x` where `parse(x)` succeeds, `parse(format(parse(x))) == parse(x)` and `isValid(x) == isValid(format(parse(x)))`.

## Open points

1. **Segment checks in `isValid`.** `dr-a19` gives a segment table headed "Códigos TR Válidos", but the only validation test the reports state is the mod 97 test. Today `isValid` checks the check digits only (R6). Pietro decides whether it also checks J (1 to 9), TR per J and OOOO per J. If yes, the examples and the TR table become normative, and J = 0 becomes invalid. `getInfo` fields also wait for this decision.
2. **Two DD values pass for r = 0, 1 and 96 (R5).** Generation never gives 00, 01 or 99. The literal test accepts them. Pietro decides: reject them (stricter than the literal rule, needs a D-decision) or accept them (literal). Example: `1000046-01.2025.8.26.0000`.
3. **How `generate` picks NNNNNNN, AAAA, J, TR and OOOO.** Random digits can give segments that do not exist. Fixed or table-valid values give plausible numbers. Pietro decides. Until then only R4 is promised.
4. **TR order for J = 6, 8 and 9.** `dr-a19` calls the order "ordem alfabética UF", but its list (AC, AL, AP, AM, ...) is not a UF-code sort. It matches a full-name sort except SE and SP are swapped (SE is 25, SP is 26). Read the order from the Res. 65/2008 annex before coding any TR lookup.
5. **J = 7 (Justiça Militar da União).** Anexo V was not fully extracted in the report. The military circuit codes are unknown.
6. **Amendments.** `dr-a19` says Res. CNJ 223/2016 amends 65/2008. `sources-5` #057 says Res. CNJ 477/2022 amends it. Neither text on §2 has been read. Confirm §2 is unchanged and whether 477/2022 is the only amendment in force (sources-5 open item).
7. **Real-number examples.** The three real numbers come from the report (ADI 7898, a TRF3 process, the br-validators vector). We have not checked them at source. They stay `secondary` until checked.
8. **Annex location.** `dr-a19` puts the example numbers in Anexos I to VII and the algorithm in Anexo VIII. Confirm both when the Res. text is read.
