# Voter registration number, título de eleitor (`voterId`)

> Catalog (generated, do not edit): family `check-digit-documents` · `voterId.format` (hold, DEC-43), `voterId.generate` (consensus, cited), `voterId.getInfo` (consensus, cited), `voterId.isValid` (consensus, cited), `voterId.parse` (consensus, cited)
>
> PT-BR is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.

## What it is

The título de eleitor is the voter registration number. TSE Res. 23.659/2021 art. 36 parágrafo único and Res. 20.132/1998 art. 10 parágrafo único define the number as **up to 12 digits** (`até 12 algarismos`): up to 8 sequence digits (leading zeros dropped at issue), 2 digits for the UF code of issue (01 to 28; 28 is abroad), and 2 check digits. This library uses a fixed 12-digit canonical form (convention). The UF code is the state where the registration was first issued. It does not change when the voter moves.

Both TSE texts were read on 2026-12-21 (`spec/evidence`). They confirm the layout (up to 12 digits, UF table 01-28) and the Modulo 11 inputs (DV1 over the sequence; DV2 over UF + DV1). They do not state weights, remainder map, SP/MG rule, leading-zero validity rule, or 13-digit form: all of those remain community consensus (`dr-a4`).

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `res-tse-23659-2021` | Resolução TSE 23.659/2021 | 1 | art. 36 par. único; art. 140 | read | Text read 2026-12-21 (`spec/evidence`). Confirms: up to 12 digits (leading zeros of the sequence dropped at issue), UF table 01-28 (same codes and order), and "Módulo 11" inputs (DV1 over the sequence; DV2 over UF + DV1). Does not give weights, remainder map, SP/MG rule, or 13-digit form. Art. 140 revokes Res. TSE 21.538/2003 (and "disposições em contrário"); does not name 20.132/1998. |
| `res-tse-20132-1998` | Resolução TSE 20.132/1998 art. 10 | 1 | art. 10 par. único | read | Text read 2026-12-21 (`spec/evidence`, PDF). Same wording as 23.659/2021: up to 12 digits, UF table 01-28, two mod-11 check digits (first on the sequence, second on UF + first). No weights, remainder map, or SP/MG rule. Not revoked by name in art. 140 of Res. 23.659/2021 ("disposições em contrário" only); whether it remains in force is unconfirmed (open point 1). |
| `dr-a4` | Secondary research compilation (Dec 2026), A4 Título de eleitor | 2 | section A4 | read | Full algorithm, UF table 01-28, weights, SP/MG remainder-0 rule (consensus), the 13-digit gap, 4 worked examples. |

What the sources do **not** settle: the weights and the SP/MG rule in an official text; the 13-digit form; a display mask.

Wrong citations, do not re-add: Lei 12.309/2010 (LDO 2011) and Lei 15.321/2025 art. 163 (LDO 2026, CPF masking). Neither is voter law.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `voterId.isValid` | predicate | `(value: string, options?) -> bool` | `mode`: `permissive` (default) or `strict` (DEC-65, C-MODE-1) | `invalid_argument` for a bad `mode`; otherwise none (returns `false`) |
| `voterId.format` | format · **hold (DEC-43)** | `(value: string) -> string` | none; output is open point 3 | `invalid_input` |
| `voterId.parse` | parse | `(value: string) -> string` | none | `invalid_input` |
| `voterId.generate` | generate | `() -> string` | none | none |
| `voterId.getInfo` | inspect | `(value: string) -> record<VoterIdInfo>` where `VoterIdInfo = { uf: string }` (R10) | none | `invalid_input`, `invalid_check_digit` |

## Normalisation

- C-NORM-1, C-NORM-2, C-NORM-4, C-NORM-7 and C-NORM-8 apply.
- Separators (C-NORM-3): ASCII space only. No mask is known, so no other separator is declared. `.` and `-` are invalid characters (convention, open point 3).
- Alphabet: ASCII digits `0`-`9`. No letters.
- Length: exactly 12 after normalisation (a convention of this spec; TSE texts say "up to 12 digits", dropping leading zeros at issue). The 13-digit SP and MG form is a hold (R9), not padding.
- Canonical form: 12 digits, for example `102345670388`.
- Display mask: none in any source we read. Open point 3.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `voterId.R1` | The canonical form is 12 digits: positions 1-8 are the sequence, 9-10 are the UF code, 11-12 are the check digits DV1 and DV2. TSE texts define "up to 12 digits" (dropping leading zeros of the sequence at issue); requiring exactly 12 digits is a choice of this spec. Any other length is invalid (except the hold in R9) | all | `res-tse-23659-2021` art. 36 par. único; `res-tse-20132-1998` art. 10 par. único; `dr-a4` (fixed 12) | consensus | cited |
| `voterId.R2` | The alphabet is ASCII digits. Only the ASCII space is removed as a separator (C-NORM-3). Any other character makes the value invalid | all | C-NORM-3 | convention | n/a |
| `voterId.R3` | The UF code (positions 9-10) names the UF of issue. Valid codes: 01 SP, 02 MG, 03 RJ, 04 RS, 05 BA, 06 PR, 07 CE, 08 PE, 09 SC, 10 GO, 11 MA, 12 PB, 13 PA, 14 ES, 15 PI, 16 RN, 17 AL, 18 MT, 19 MS, 20 DF, 21 SE, 22 AM, 23 RO, 24 AC, 25 AP, 26 RR, 27 TO, 28 Exterior (our abbreviations; TSE texts list the names and "Exterior (ZZ)") | isValid, generate, getInfo | `res-tse-23659-2021` art. 36 par. único b; `res-tse-20132-1998` art. 10 par. único b | official | read |
| `voterId.R4` | A UF code outside 01-28 makes the value invalid. `dr-a4` gives the range "01 a 28" and no express rejection rule. Rejecting the other codes is our reading of that range | isValid | `dr-a4` (range) | consensus | cited |
| `voterId.R5` | DV1 (position 11): s1 = Σ d[i] × (i + 1) for i = 1..8 (weights 2, 3, …, 9 on sequence positions 1-8). r1 = s1 mod 11. dv1 = map(r1, UF) from R7. TSE texts confirm only "Módulo 11" over the sequence; weights 2..9 are community consensus (`dr-a4`) | isValid, generate | `res-tse-23659-2021` art. 36 par. único c (input); `res-tse-20132-1998` art. 10 par. único c (input); `dr-a4` item 1 (weights, consensus) | consensus | cited |
| `voterId.R6` | DV2 (position 12): s2 = 7 × d9 + 8 × d10 + 9 × dv1, where d9 and d10 are the UF digits and dv1 is the DV1 digit as written. r2 = s2 mod 11. dv2 = map(r2, UF) from R7. TSE texts confirm only "Módulo 11" over UF + DV1; weights 7, 8, 9 are community consensus (`dr-a4`). This doc reads dv1 as written, also in permissive mode (open point 5) | isValid, generate | `res-tse-23659-2021` art. 36 par. único c (input); `res-tse-20132-1998` art. 10 par. único c (input); `dr-a4` item 2 (weights, consensus) | consensus | cited |
| `voterId.R7` | Remainder map, used for DV1 and DV2 (table below). Remainder 10 gives 0. Remainder 0 gives 0, except for UF 01 and 02 (SP and MG): strict gives 1 only, permissive accepts 0 or 1. Other remainders give the remainder itself. Neither TSE text contains this map or the SP/MG rule (they say only "Módulo 11"); it is community consensus (`dr-a4`) | isValid, generate | `dr-a4` item 1 and item 2 (map and SP/MG rule, consensus); C-MODE-1, DEC-65 | consensus | cited |
| `voterId.R8` | `isValid` is true only if R1 to R4 hold and dv1 and dv2 are in their R7 map for the chosen mode. Strict accepts a subset of permissive (C-MODE-2) | isValid | R1-R7; DEC-65 | consensus | cited |
| `voterId.R9` | 13-digit SP and MG numbers (9 sequence digits, UF, 2 check digits) are a hold. `isValid` returns `false`. `dr-a4` reports that an open-data validator accepts this form, but no weight for the 9th sequence position was found | isValid | DEC-60; `dr-a4` (gap); catalog holds | convention | unconfirmed |
| `voterId.R10` | `getInfo` returns the UF of issue from the UF code in R3. The code stays after a transfer (`dr-a4`). `uf` is a `string` (C-NORM-9): the two-letter UF code, or "Exterior" for code 28, the wording of `dr-a4` | getInfo | `dr-a4` (UF table, transfer) | consensus | cited |
| `voterId.R11` | `getInfo` requires a value valid in the default mode, permissive (C-SIG-6). A wrong check digit gives `invalid_check_digit`. Any other failure gives `invalid_input`: a wrong shape, a UF code outside 01-28 (R4 is a structure rule) and the 13-digit form (R9) | getInfo | C-SIG-6, C-ERR-1 | convention | n/a |
| `voterId.R12` | `parse` returns the 12-digit canonical form of a value that passes R1 and R2 (shape only, C-SIG-2). It does not check the UF range or the check digits | parse | C-SIG-2, C-NORM-6 | convention | n/a |
| `voterId.R13` | `format` returns the display mask. No source gives one, so `format` is not specified until open point 3 is decided | format | none | n/a | unconfirmed |
| `voterId.R14` | `generate` returns a 12-digit value that passes R1 to R8 in strict mode, so it is valid in every mode (C-MODE-3, C-SIG-5). Sequence digits are uniform random. The UF is drawn from 01-28 (our choice). The result is test data only: a generated number can belong to a real voter | generate | C-MODE-3, C-SIG-5 | convention | n/a |

**Remainder map for DV1 and DV2 (R7)**

| r (s mod 11) | UF other than 01 and 02 | UF 01 or 02, strict | UF 01 or 02, permissive |
|---|---|---|---|
| 0 | 0 | 1 | 0 or 1 |
| 1 | 1 | 1 | 1 |
| 2 | 2 | 2 | 2 |
| 3 | 3 | 3 | 3 |
| 4 | 4 | 4 | 4 |
| 5 | 5 | 5 | 5 |
| 6 | 6 | 6 | 6 |
| 7 | 7 | 7 | 7 |
| 8 | 8 | 8 | 8 |
| 9 | 9 | 9 | 9 |
| 10 | 0 | 0 | 0 |

Note that the DV is the remainder itself, not 11 minus it.

**Worked example (`dr-a4`, `102345670388`, RJ):** sequence `10234567`, UF `03`, DV `88`. s1 = 1·2 + 0·3 + 2·4 + 3·5 + 4·6 + 5·7 + 6·8 + 7·9 = 195. r1 = 8, dv1 = 8. s2 = 0·7 + 3·8 + 8·9 = 96. r2 = 8, dv2 = 8. Both match: valid in both modes.

## Edge cases

- `""` and `"   "`: `isValid` false. `format` and `parse` raise `invalid_input` (R1). Convention.
- `"1023 4567 0388"`: the spaces are removed, the value is canonical `102345670388`, valid (R2, C-NORM-3). Convention.
- `"1023.4567.0388"` or `"1023-4567-0388"`: `.` and `-` are not separators in this domain, so invalid (R2). Convention. Open point 3 decides whether a mask adds them.
- 11 digits, or 12 digits with a letter: invalid (R1, R2).
- 13 digits: `isValid` false in every case. For SP and MG this is the hold in R9. For other UFs it is R1.
- Fullwidth or Arabic-Indic digits: invalid (C-NORM-4).
- Leading zeros are significant: `"004356870906"` (UF 09, SC) is valid (C-NORM-1; choice of this spec — the TSE texts say leading zeros are dropped at issue and do not specify whether a 12-digit padded value is valid).
- UF `00`, or `29` to `99`: `isValid` false (R4). The check digits may match; the UF decides. Example: `102345672984` (sequence `10234567`, UF `29`, DVs `84`) has DVs that match the sequence, and is invalid by R4.
- UF `28` (Exterior): a normal check. It is valid when the DVs match. Example: `102345672887` is valid. `getInfo` returns "Exterior" (R10).
- SP and MG remainder 0: `"100000010116"` (SP, DV1 = 1) and `"100000080281"` (MG, DV2 = 1) are valid in both modes. `"100000010108"` (SP, DV1 = 0) is valid in permissive and invalid in strict. `"100000080280"` (MG, DV2 = 0) is the same.
- No all-same rule exists for voter ID in any source. The library does not add one (no convention).
- A value longer than 256 characters: `isValid` false (C-NORM-8).
- An integer in a dynamic language: `isValid` false (C-NORM-1).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `102345670388` | isValid | true (both modes) | R1, R3 (03 RJ), R5 (r1 = 8), R6 (r2 = 8) | secondary | `dr-a4` item 1 (s1 = 195, s2 = 96). First example in `dr-a4` |
| `004356870906` | isValid | true (both modes) | R5 (r1 = 10, dv1 = 0), R6 (r2 = 6) | secondary | `dr-a4` item 1 (s1 = 230, s2 = 72) |
| `100000010116` | isValid | true (both modes) | R7 (SP, r1 = 0, dv1 = 1) | secondary | `dr-a4` item 1 (s1 = 11, s2 = 17) |
| `100000080281` | isValid | true (both modes) | R7 (MG, r2 = 0, dv2 = 1) | secondary | `dr-a4` item 2 (s1 = 74, s2 = 88) |
| `100000010108` | isValid | true (permissive), false (strict) | R7 (SP, r1 = 0, dv1 = 0), R6 (s2 = 8, r2 = 8) | derived | computed here |
| `100000080280` | isValid | true (permissive), false (strict) | R7 (MG, r2 = 0, dv2 = 0) | derived | computed here |
| `100000010302` | isValid | true (both modes) | R7 (UF 03, r1 = 0 gives 0: not SP or MG), R6 (r2 = 2) | derived | computed here (s1 = 11, s2 = 24) |
| `102345670389` | isValid | false | R6 (dv2 must be 8) | derived | `getInfo` gives `invalid_check_digit` |
| `102345672984` | isValid | false | R4 (UF 29) | derived | DVs match the sequence; UF out of range |
| `102345672887` | isValid | true | R3 (UF 28, Exterior) | derived | computed here (s1 = 195, s2 = 150) |
| `1023456703888` | isValid | false | R9 (13 digits) | convention | hold (DEC-60) |
| `10234567038` | isValid | false | R1 | convention | C-NORM-7 |
| `102345670388` | getInfo | `{ uf: "RJ" }` | R10 | derived | UF table, `dr-a4` |
| `004356870906` | getInfo | `{ uf: "SC" }` | R10 | derived | UF table, `dr-a4` |
| `1023 4567 0388` | parse | `102345670388` | R12 | convention | C-NORM-3 |
| `10234567038` | parse | error `invalid_input` | R1 | convention | C-NORM-7 |
| n/a | generate | 12 digits, `isValid` true in strict mode | R14 | model | property (oracle) |

Round-trip (C-SIG-3, pending open point 3): for every `x` where `parse(x)` succeeds, `isValid(x) == isValid(parse(x))`.

## Open points

1. **TSE text (read).** `res-tse-23659-2021` and `res-tse-20132-1998` were read on 2026-12-21 (`spec/evidence`). Art. 140 of Res. 23.659/2021 revokes Res. 21.538/2003 by name and "disposições em contrário", without naming 20.132/1998 (its status remains unconfirmed). Because the texts give no weights, remainder map, SP/MG rule, or 13-digit form, the check-digit rules remain `consensus`/`cited`. Also open: accept fewer than 12 digits ("up to 12 digits") or keep exactly 12.
2. **SP and MG rule (R7).** `dr-a4` says the rule is not in the TSE text. It is a consensus of open-data validators. Default is permissive (DEC-65). Open: should the default stay permissive, and should `strict` reject the 0 case or only accept 1?
3. **Display mask (R13, `format`).** No source gives a mask. Open: use canonical 12 digits only, or a mask from the TSE text once read? Until then `format` is not specified.
4. **`getInfo` shape and errors (R10, R11).** Settled: `{ uf }` with the two-letter code, "Exterior" for code 28 (the `dr-a4` wording, as `dr-a4` gives no code), and `invalid_input` for a UF outside 01-28 and for the 13-digit form. A field name change would need a new decision.
5. **DV2 uses DV1 as written (R6).** `dr-a4` says the DV2 sum uses the DV1 digit. In permissive mode the digit can be 0 or 1, so DV2 depends on which one is written. We read it as written. A validator that uses the computed DV1 would give different results for the example `100000010108`. Confirm once the TSE text is read.
6. **13-digit SP and MG form (R9).** The weight for the 9th sequence position is not in any source we have. Format and parse for 13 digits are not decided (`invalid_input` or `unsupported`). Blocks the full SP and MG check (DEC-60 hold).
7. **Wrong citations.** Lei 12.309/2010 and Lei 15.321/2025 art. 163 are not voter law. Do not re-add them.
