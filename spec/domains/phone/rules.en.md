# Phone (`phone`)

> Catalog (generated, do not edit): family `contact` · `phone.format` (consensus, cited), `phone.generate` (consensus, cited), `phone.isValid` (consensus, cited), `phone.isValidLandline` (consensus, cited), `phone.isValidMobile` (consensus, cited), `phone.isValidService` (consensus, unconfirmed), `phone.parse` (consensus, cited), `phone.removeInternationalDialingCode` (consensus, cited)
>
> PT-BR is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.

## What it is

The Brazilian telephone number under the ANATEL numbering plan. A national number is a 2-digit area code (DDD) followed by a subscriber number. Today (Anatel Res. 749/2022, arts. 11 I a and 12 I a): 8 digits for fixed/STFC and SCM (starts with `2` to `6`) or 9 digits for mobile/SMP (starts with `7`, `8` or `9`). From 1 March 2027 (Anatel Res. 777/2025, arts. 21-22, Acórdão 202/2025): 8 digits for fixed/STFC (starts with `2` to `5`) or 9 digits for mobile/SMP (starts with `8` or `9`, with `6` assigned to SCM). Phone numbers have no check digit, so `isValid` checks the numbering plan only. Service numbers (3-digit utility codes, arts. 9 II and 13-14, and 10-digit CNG — 11 dialed digits with the national `0`, arts. 18 and 28 of Res. 749/2022) are a separate class and are not accepted by `isValid`.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `anatel-res-749-2022` | Resolução Anatel 749, de 15/03/2022 (Regulamento de Numeração) | 1 | arts. 9 II, 11, 12, 13-14, 18, 28 | read | Text read 2026-12-21 (`spec/evidence`). Art. 11 I a): fixed `2` to `6` (STFC/SCM). Art. 12 I a): mobile `7`, `8` and `9` (SMP; `700` SMGS). Arts. 18 and 28: CNG (`300`, `303`, `500`, `800`, `900`, 10 digits; 11 with national `0`). Art. 9 II and arts. 13-14: 3-digit SUP. Does not contain a DDD list or the `06/11/2016` date. Art. 11 II (`"57"`) was revoked by Res. 768/2024. |
| `anatel-res-777-2025` | Resolução Anatel 777, de 28/04/2025 (RGST) | 1 | arts. 21-23 | read | Text read 2026-12-21 (`spec/evidence`). Arts. 21-23 amend Res. 749 arts. 11, 12 and 21 effective **1 March 2027** (Acórdão 202/2025): fixed `2` to `5` (STFC), mobile `8` and `9` (SMP) and `6` (SCM), plus `700` (SMGS/SMP satellite). |
| `dr-a11` | Secondary research compilation (Dec 2026), section A11 (Telefones e 67 DDDs) | 2 | section A11 | read | Source of the DDD table and the `06/11/2016` date (cited to a secondary site). Our check: the 67 codes in the table are internally consistent (27 UFs, count 67, equal to 11..99 minus the 8 codes ending in 0 minus the 14 listed exclusions). That checks the compilation, not Anatel. |
| `anatel-pgcn` | Anatel `pgcn.zip` (municipality to CN) | 1 | `CN` column (DDD) | read | Read in full 2026-12-20 (`spec/evidence`). Its 67 current `CN` codes equal the table below, and its municipality codes equal the DTB 2025 set. See `areaCode`. |
| `dr-a15` | Secondary research compilation (Dec 2026), section A15 (Pix), E.164 phone key | 2 | E.164 form | read | Source of the `+55` E.164 form. The Pix key pattern it prints is for Pix keys, not this function. |
| `anatel-res-794-2026` | Resolução Anatel 794, de 06/11/2026 | 1 | art. 1 | read | Text read 2026-12-21 (`spec/evidence`). Amends only the RGST (Res. 777) to add arts. 179-A to 179-C on visitor users. No numbering rule depends on it. |

What the sources do **not** settle: the official list of 67 DDDs (Res. 749 has no DDD list; `pgcn.zip` data is not parsed yet), the `06/11/2016` date (not in Res. 749), and the list of valid 3-digit utility codes (art. 14 leaves them to specific Anatel acts).

Wrong, revoked or unsupported citations, do not re-add:

- **Res. Anatel 755/2022 (`anatel-res-755-2022`):** revoked by Res. Anatel 768, of 19/08/2024. Art. 6 revoked the numbering annex of Res. 749 within 30 days. No rule below depends on it.
- Res. Anatel 553/2010 and "DDD 11 from July 2012" are not sources. `dr-a11` says 553/2010 was not in the texts it read, so both rest on memory only.
- The phrase "030311 prefix obligation revoked" is wrong. `dr-a11` says `0303`. Use `0303`.
- The revocation of the `0303` obligation for telemarketing rests on a YouTube video cited in `dr-a11`. Weak. Not used by any rule.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `phone.isValid` | predicate | `(value: string) -> bool` | none (see R8: DDD always checked) | none (returns `false`) |
| `phone.format` | format | `(value: string) -> string` | none | `invalid_input` |
| `phone.generate` | generate | `(options?) -> string` | `formatted: bool = false` | `invalid_argument` (bad option only) |
| `phone.removeInternationalDialingCode` | convert | `(value: string) -> string` | none | `invalid_input` |
| `phone.isValidLandline` | predicate | `(value: string) -> bool` | none | none (returns `false`) |
| `phone.isValidMobile` | predicate | `(value: string) -> bool` | none | none (returns `false`) |
| `phone.isValidService` | predicate | `(value: string) -> bool` | none | none (returns `false`) |
| `phone.parse` | parse | `(value: string) -> string` | none | `invalid_input` (R11) |

R13 to R16 give the rules of the three predicates. R11 gives `parse`.

## Normalisation

- C-NORM-1, C-NORM-4, C-NORM-7 and C-NORM-8 apply. C-NORM-2 (trim) applies first.
- Separators (C-NORM-3, convention, DEC-11): `(`, `)`, `-` and ASCII space, at any position, any number of times. `+` is never a separator (C-NORM-3, DEC-32); a leading `+55` is handled by R9.
- Alphabet: ASCII digits `0`-`9` only. No letters.
- Length after normalisation: 10 digits (fixed) or 11 digits (mobile). No padding.
- Canonical form (C-NORM-6): DDD followed by the subscriber number, digits only. `1133333333` (fixed), `11999999999` (mobile).
- Display mask (convention): `DD NNNN-NNNN` for fixed, `DD NNNNN-NNNN` for mobile. `dr-a11` shows `11 3333-3333` and `11 99999-9999` as examples. The parenthesised form `(11) 99999-9999` is not in any source we have.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `phone.R1` | After normalisation, the value is 10 digits (fixed) or 11 digits (mobile): a 2-digit DDD and a subscriber number. Any other length is invalid | all | `dr-a11` (8 and 9 digits after DDD), C-NORM-7 | consensus | cited |
| `phone.R2` | Separators are `(`, `)`, `-` and space, any position, any number of times. A `+` is not a separator: it is accepted only as the leading `+55` removed by R9. Any other `+`, and any other symbol, makes the value invalid for `isValid`, `format` and `parse` | all | C-NORM-3 (see Open point 2) | convention | n/a |
| `phone.R3` | The DDD (first 2 digits of the canonical form) must be one of the 67 codes in the table below | isValid, isValidLandline, isValidMobile | `anatel-pgcn` (`CN` of the current rows, read 2026-12-20; see `areaCode.R1`); `dr-a11` (same 67 codes; Res. 749 contains no DDD list) | official | read |
| `phone.R4` | Mobile subscriber: 9 digits. Today (Res. 749/2022 art. 12 I a): first digit `7`, `8` or `9` (SMP; `700` SMGS). From 1 March 2027 (Res. 777/2025 art. 22): `8` or `9` (SMP) and `6` (SCM); `700` SMGS/SMP satellite. The `06/11/2016` date (9th digit nationwide) comes from a secondary site via `dr-a11`, not from Res. 749 | isValid, format, generate | `anatel-res-749-2022` art. 12 I a; `anatel-res-777-2025` art. 22; `dr-a11` (2016 date) | official | cited (2016 date) |
| `phone.R5` | Fixed subscriber: 8 digits. Today (Res. 749/2022 art. 11 I a): first digit `2` to `6` (STFC/SCM). From 1 March 2027 (Res. 777/2025 art. 21): first digit `2` to `5` (STFC) | isValid, format | `anatel-res-749-2022` art. 11 I a; `anatel-res-777-2025` art. 21 | official | read |
| `phone.R6` | `isValid` is true when R1, R2 and R3 hold and the subscriber number satisfies R4 (9 digits) or R5 (8 digits). A 10-digit value with a mobile-shaped subscriber, or an 11-digit value with a fixed-shaped subscriber, is invalid. `isValid` does not accept service numbers | isValid | R1-R5; service exclusion is convention | convention | n/a |
| `phone.R7` | Service numbers (`isValidService`, see R15 and R16): CNG covers series `300`, `303`, `500`, `800` and `900` in 10 digits (11 dialed digits with the national prefix `0`, art. 28). Public utility codes (SUP) are 3 digits (`1N2N1`), with possible extension digits (art. 14 §3). The list of valid utility codes is left to specific Anatel acts (art. 14) | isValidService | `anatel-res-749-2022` art. 9 II, arts. 13-14, 18, 28 | official | read (utility code list: unconfirmed) |
| `phone.R8` | DDD check is always on (DEC-18). `phone.isValid` takes no `mode`. The strict/permissive mode of DEC-65 applies to Pix keys only (`pixKey`) | isValid | DEC-18; DEC-65 | convention | n/a |
| `phone.R9` | `removeInternationalDialingCode`: after trimming, a leading `+55` is removed and the rest of the value is returned unchanged (separators kept). A bare `55` is not removed. A value with no `+55` prefix is returned unchanged. An empty value, or nothing left after the removal, raises `invalid_input` (C-ERR-1) | removeInternationalDialingCode | `+55` form: `dr-a15` (E.164 form). Bare `55` not removed: DDD 55 is in the table (RS) | convention | cited (the `+55` form only) |
| `phone.R10` | `format` checks R1 and the subscriber rule (R4 or R5). Separators outside the list (cases 0007 and 0008, `+55 11 99999-9999` and `11/3333-3333`) already fail earlier, in R2. It does not check R3 (C-SIG-2: shape only). It returns `DD NNNN-NNNN` for a fixed number (8-digit subscriber, R5) and `DD NNNNN-NNNN` for a mobile number (9-digit subscriber, R4): one space after DD and a hyphen before the last four digits. These are the `phone.format` cases, which all ten languages pass | format | C-SIG-2; mask from `dr-a11` examples | convention | cited (examples) |
| `phone.R11` | `parse` returns the canonical form (C-NORM-6) of a value that passes the shape checks of R10. It does not check R3 | parse | C-SIG-2, C-NORM-6 | convention | n/a |
| `phone.R12` | `generate` returns a valid mobile number: DDD chosen from the 67 codes, subscriber 9 digits starting with `9`. It is canonical unless `formatted: true`. Test data only: a generated number can belong to a real person | generate | C-SIG-5, C-MODE-3 | convention | n/a |

| `phone.R13` | `isValidLandline` is true when R1, R2 and R3 hold and the subscriber number satisfies R5 (8 digits, first digit 2 to 6 today). A mobile or a service number is false | isValidLandline | R1-R3, R5; `anatel-res-749-2022` art. 11 I a | convention | - |
| `phone.R14` | `isValidMobile` is true when R1, R2 and R3 hold and the subscriber number satisfies R4 (9 digits, first digit 7, 8 or 9 today). A fixed or a service number is false | isValidMobile | R1-R4; `anatel-res-749-2022` art. 12 I a | convention | - |
| `phone.R15` | `isValidService` is true for a value that is exactly 10 digits after trim and separators (R2), whose first three digits are `300`, `303`, `500`, `800` or `900` (the CNG series of art. 18 I to V). No DDD check: a CNG has no DDD. A value with a leading `0` (the 11 dialled digits of art. 28) is false: the national prefix is not handled | isValidService | `anatel-res-749-2022` art. 18 I to V, art. 28 | official | read |
| `phone.R16` | `isValidService` is false for the 3-digit utility codes (SUP, arts. 9 II and 13-14). The list of valid SUP codes is left to specific Anatel acts (art. 14, open point 8), so the function does not accept any SUP code yet | isValidService | `anatel-res-749-2022` art. 14 (list left to acts); scope choice | convention | - |

### The 67 DDDs

Source: `dr-a11` (status cited: the table comes from a secondary compilation). The 27 UFs add up to 67 codes.

| UF | DDDs | Notes from `dr-a11` |
|---|---|---|
| SP | 11, 12, 13, 14, 15, 16, 17, 18, 19 | |
| RJ | 21, 22, 24 | |
| ES | 27, 28 | |
| MG | 31, 32, 33, 34, 35, 37, 38 | |
| PR | 41, 42, 43, 44, 45, 46 | 42 includes Porto União (SC). Some PR municipalities use 47 or 49 |
| SC | 47, 48, 49 | 47 includes Rio Negro (PR). Porto União (SC) uses 42 |
| RS | 51, 53, 54, 55 | |
| DF | 61 | 61 also covers 12 Entorno municipalities of GO |
| GO | 62, 64 | 12 GO municipalities use 61 |
| MT | 65, 66 | |
| MS | 67 | 67 covers all 79 MS municipalities (secondary source, via `dr-a11`) |
| TO | 63 | |
| AC | 68 | |
| RO | 69 | |
| PA | 91, 93, 94 | |
| AM | 92, 97 | |
| RR | 95 | |
| AP | 96 | |
| BA | 71, 73, 74, 75, 77 | |
| SE | 79 | |
| PE | 81, 87 | |
| AL | 82 | |
| PB | 83 | |
| RN | 84 | |
| CE | 85, 88 | |
| PI | 86, 89 | |
| MA | 98, 99 | |

Exclusions (`dr-a11`): the candidates are 11 to 99 (89 codes). Out: every code ending in 0 (20, 30, 40, 50, 60, 70, 80, 90) and the 14 codes 23, 25, 26, 29, 36, 39, 52, 56, 57, 58, 59, 72, 76, 78. 89 - 8 - 14 = 67. Codes outside 11 to 99 (for example `10`) are not DDDs.

## Known future change, not yet in force

On 1 March 2027 the ranges of Anatel Res. 777/2025 (arts. 21-22, Acórdão 202/2025) take effect: fixed `2` to `5` (STFC, `phone.R5`), mobile `8` and `9` (SMP, `phone.R4`) and `6` (SCM). Until then the Res. 749/2022 ranges above hold, and `isValid`, `format` and `generate` follow them. No rule with a date exists yet (C-SIG-11). How to encode the change is open point 9.

## Edge cases

- `""` and `"   "`: `isValid` false; `format` and `parse` raise `invalid_input`. Rule: C-SIG-1 and R1. Convention.
- `"11 3333-3333"`, `"11-99999-9999"`, `"(11) 99999-9999"`: all valid. Separators at any position (R2). Convention.
- `"11/3333-3333"`, `"11.3333.3333"`: `/` and `.` are not separators, so invalid (C-NORM-3, DEC-11). Convention.
- `"+55 11 99999-9999"`: `isValid` false, because `+` is not a separator (R2). `removeInternationalDialingCode` first, then `isValid`, gives true. Convention, see Open point 2.
- `"+1 (2)99999-9999"`: `isValid` false under R2. If `+` were removed as a separator, the digits `12999999999` would read as DDD 12 plus a mobile and give true. This is the reason for R2 and for `+` never being a separator.
- `"55 3333-3333"`: valid (DDD 55 is in the RS list). `removeInternationalDialingCode` returns it unchanged (R9).
- `"011 99999-9999"`: invalid (12 digits). The trunk `0` is not handled (Open point 4).
- `"1133333"` (too short), `"1199999999999"` (too long): invalid (R1). No padding, no truncation.
- `"1199999999"`: 10 digits, subscriber starts with `9`, so it is neither a fixed nor a mobile number. Invalid (R6).
- `"11 9999-9999"`: 8-digit subscriber starting with `9`. Invalid (R5).
- `"11 1333-3333"`: fixed subscriber starting with `1`. Invalid (R5).
- `"10 99999-9999"` and `"10998765432"`: DDD `10` is not in the table. Invalid (R3).
- `"11999999999"` (nine 9s) and `"11 22222222"` (eight 2s): valid. No source rejects repeated digits. Convention: we add no such rule.
- Letters (`"11 3333-333A"`), fullwidth or Arabic-Indic digits (`"１１ ９９９９９-９９９９"`): invalid (C-NORM-4).
- Leading `0` before DDD (`"0 11 ..."`): invalid (R1). Trunk codes are out of scope.
- A value longer than 256 characters: `isValid` false without further work (C-NORM-8).
- No remainder map: phone numbers have no check digit, so there is no remainder branch to cover.
- A number that passes every rule may still be unassigned or inactive. `isValid` does not check that (no source for a live lookup). Convention.

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `11 3333-3333` | isValid | true | R1, R3, R5 | secondary | `dr-a11` example (fixed) |
| `11 99999-9999` | isValid | true | R1, R3, R4 | secondary | `dr-a11` example (mobile) |
| `(11) 99999-9999` | isValid | true | R1, R2, R3, R4 | derived | computed from R1-R4 |
| `12 99999-9999` | isValid | true | R3, R4 | derived | DDD 12 is in the SP list |
| `55 3333-3333` | isValid | true | R3, R5 | derived | DDD 55 is in the RS list |
| `11 1333-3333` | isValid | false | R5 | derived | fixed subscriber starts with 1 |
| `11 9999-9999` | isValid | false | R5 | derived | 8-digit subscriber starts with 9 |
| `1199999999` | isValid | false | R6 | derived | 10 digits, neither shape |
| `10 99999-9999` | isValid | false | R3 | derived | DDD 10 not in the table |
| `+5510998765432` | isValid | false | R2 | derived | number is the br-validators test value quoted in `dr-a11`. Result derived |
| `10998765432` | isValid | false | R3 | derived | same number, `+55` removed |
| `+55 11 99999-9999` | removeInternationalDialingCode | `11 99999-9999` | R9 | convention | `+55` form: `dr-a15` (E.164 form) |
| `55 3333-3333` | removeInternationalDialingCode | `55 3333-3333` | R9 | convention | bare `55` not removed (DDD 55) |
| `+55 11 99999-9999` | isValid | false | R2 | convention | Open point 2 |
| `+1 (2)99999-9999` | isValid | false | R2 | convention | Open point 2 |
| `1133333333` | format | `11 3333-3333` | R10 | convention | mask from `dr-a11` example |
| `11999999999` | format | `11 99999-9999` | R10 | convention | mask from `dr-a11` example |
| `1199999999` | format | error `invalid_input` | R10 | derived | 10 digits starting with 9 |
| `11 3333-3333` | parse | `1133333333` | R11 | convention | C-NORM-6 |
| `(11) 99999-9999` | parse | `11999999999` | R11 | convention | C-NORM-6 |
| `""` | isValid | false | R1 | convention | C-SIG-1 |
| `011 99999-9999` | isValid | false | R1 | derived | 12 digits |
| `generate()` | generate | 11 digits, mobile, `isValid` true | R12 | model | property (oracle) |
| `{formatted: true}` | generate | matches `^\d{2} \d{5}-\d{4}$` and `isValid` true | R12 | model | property |
| `1133333333` | isValidLandline | true | R13 | derived | fixed subscriber from `dr-a11` example |
| `11 99999-9999` | isValidLandline | false | R13 | derived | mobile subscriber |
| `11999999999` | isValidMobile | true | R14 | derived | mobile subscriber from `dr-a11` example |
| `1133333333` | isValidMobile | false | R14 | derived | fixed subscriber |
| `3001234567` | isValidService | true | R15 | derived | CNG series 300 |
| `8001234567` | isValidService | true | R15 | derived | CNG series 800 |
| `1001234567` | isValidService | false | R15 | derived | series 100 is not a CNG series |
| `190` | isValidService | false | R16 | derived | 3-digit SUP code, not accepted yet |
| `11 3333-3333` | parse | `1133333333` | R11 | convention | C-NORM-6 |

Round-trip properties (C-SIG-3): for every `x` where `parse(x)` succeeds, `parse(format(parse(x))) == parse(x)`, and `isValid(x) == isValid(format(parse(x)))`. `isValid(generate()) == true` for every draw.

## Open points

1. **DDD check is fixed (DEC-18).** `phone.isValid` always checks the DDD. The strict/permissive mode applies to Pix phone keys only (DEC-65).
2. **`+` is not a separator (DEC-32).** `+` is accepted only as the leading `+55` (R9), so `+1 (2)99999-9999` is invalid.
3. **Bare `55`.** R9 does not remove a bare `55`, because DDD 55 (RS) is real. Open: confirm this.
4. **Trunk `0` and carrier codes.** Long-distance dialing (`0` plus carrier code plus DDD) is not in any source we have. Such values are invalid today. Open: does v1 need it? If so, a source is needed.
5. **`isValid` scope.** R6 makes `isValid` = landline or mobile, and rejects service numbers. This is convention. Open: confirm this scope.
6. **Display mask.** Decided: the form of R10 (`DD NNNN-NNNN` and `DD NNNNN-NNNN`, with a space and a hyphen). It is the output the ten languages give today in the `phone.format` cases. The parenthesised form `(11) 99999-9999` is not in those cases and is not used.
7. **Anatel read, DDD gap.** `anatel-res-749-2022` and `anatel-res-777-2025` are `read` (`spec/evidence`), but Res. 749 has no DDD list and no `06/11/2016` date. The 67 codes were confirmed against the `CN` column of `pgcn.zip` on 2026-12-22 (`areaCode.R1`), so `phone.R3` is `official`.
8. **Utility codes.** R7 gives the structure (3 digits, possible extensions), while art. 14 leaves the list of valid codes to specific Anatel acts. Open: which utility codes are valid? Needed before `isValidService` gets a doc.
9. **Res. 777/2025 and 794/2026.** Arts. 21-23 of Res. 777 amend Res. 749 arts. 11, 12 and 21 effective **1 March 2027** (fixed `2`-`5`, mobile `8`-`9`, SCM `6`). Res. 794 touches visitor users only (RGST arts. 179-A to 179-C). **Decision for this contract:** `isValid`, `format` and `generate` follow today's Res. 749 ranges (R4, R5). Rules carry no dates (C-SIG-11), so the 2027 ranges need new rule ids, or a data row with `validFrom`, before **1 March 2027**. They are not encoded yet. A decision is needed before that date.
10. **Source records (resolved).** `sources.json` now records the `read` status and gaps for `anatel-res-749-2022`, `anatel-res-777-2025`, `anatel-res-794-2026`, and the revocation of `anatel-res-755-2022`.
11. **generate type.** R12 generates mobile numbers only. Open: should `generate` also return fixed numbers?
12. **Pix phone keys (not this function).** The compilation's pattern for Pix phone keys (`^\+55[1-9]{2}9\d{8}$`, `dr-a15` E.164 form) accepts mobile numbers only. Open: how should the `pixKey` doc handle this, including DEC-65's mode?
13. **Active numbers.** `isValid` does not check that a number is assigned or active. No source gives a lookup, and none is planned.
