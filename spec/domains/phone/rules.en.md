# Phone (`phone`)

> Provenance: **official** · Source status: **report** · Family: `contact` · Catalog: `phone.isValid`, `phone.format`, `phone.generate`, `phone.removeInternationalDialingCode` · Later phase (not in this doc's functions): `phone.isValidLandline`, `phone.isValidMobile`, `phone.isValidService`, `phone.parse` · Status: ship (D9, D18)
>
> PT-BR is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.

## What it is

The Brazilian telephone number under the ANATEL numbering plan. A national number is a 2-digit area code (DDD) followed by a subscriber number: 8 digits for a fixed line (starts with 2 to 5) or 9 digits for a mobile (starts with 9). Phone numbers have no check digit, so `isValid` checks the numbering plan only. Service numbers (utility codes and CNG, arts. 27-28 of Res. 749/2022) are a separate class and are not accepted by `isValid`.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `anatel-res-749-2022` | Resolução Anatel 749, de 15/03/2022 (Regulamento de Numeração) | 1 | arts. 27-28 (utility, CNG) | report | Anatel site returned HTTP 520 to us (Phase 1, and again on 2026-12-20). Text not read. A11 cites the CNG and utility articles to this act, and cites the fixed and mobile digit rules and the 06/11/2016 date to a secondary site (`dr-a11` ref 11), not to the act. |
| `anatel-res-777-2025` | Resolução Anatel 777, de 28/04/2025 (RGST) | 1 | DOU 30/04/2025 | report | A11 says it changed arts. 11, 12 and 21 of Res. 749. We have not read it and do not know whether those articles touch the rules below. |
| `dr-a11` | Deep research, section A11 (Telefones e 67 DDDs) | 2 | `deep-research.txt` lines 266-391 | read | Source of the DDD table, digit rules and CNG and utility structure. Our check: the 67 codes in the table are internally consistent (27 UFs, count 67, equal to 11..99 minus the 8 codes ending in 0 minus the 14 listed exclusions). That checks the report, not Anatel. |
| `anatel-pgcn` | Anatel `pgcn.zip` (municipality to CN) | 1 | `CN` column (DDD) | read (header only) | Header verified. Data not read. It could confirm the 67-DDD list once the data is parsed. |
| `dr-a15` | Deep research, section A15 (Pix), E.164 phone key | 2 | `deep-research.txt` line 464 | read | Source of the `+55` E.164 form. The Pix key pattern it prints is for Pix keys, not this function. |
| `anatel-res-755-2022` | Resolução Anatel 755/2022 | 1 | (none) | report | Cited in A11 and D9. Not in `sources.json`. Revoked the fixed PGCN annex from 31/12/2022 (A11). No rule below depends on it. Proposed id, see Open points. |
| `anatel-res-794-2026` | Resolução Anatel 794, de 06/11/2026 | 1 | (none) | report | Cited in A11 and D9. Not in `sources.json`. A11 says it changes visitor users only. No rule below depends on it. Proposed id, see Open points. |

What the sources do **not** settle: the text of Res. 749 (the act itself, not the report), whether the 67 codes are the Anatel list or a secondary copy, and the list of valid 3-digit utility codes (art. 27 gives the structure only).

Wrong or unsupported citations, do not re-add:

- Res. Anatel 553/2010 and "DDD 11 from July 2012" appear in Phase 1 `rules.md` section 6 as memory only. A11 says 553/2010 was not in the texts it read. Not a source.
- Summary D9 says "030311 prefix obligation revoked". A11 says `0303`. Use `0303`.
- The revocation of the `0303` obligation for telemarketing rests on a YouTube video (A11 ref 12). Weak. Not used by any rule.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `phone.isValid` | predicate | `(value: string) -> bool` | none (see R8: DDD always checked) | none (returns `false`) |
| `phone.format` | format | `(value: string) -> string` | none | `invalid_input` |
| `phone.generate` | generate | `(options?) -> string` | `formatted: bool = false` | none |
| `phone.removeInternationalDialingCode` | convert | `(value: string) -> string` | none | `invalid_input` |
| `phone.isValidLandline` | predicate (behaviour doc: later phase) | `(value: string) -> bool` | none | none |
| `phone.isValidMobile` | predicate (behaviour doc: later phase) | `(value: string) -> bool` | none | none |
| `phone.isValidService` | predicate (behaviour doc: later phase) | `(value: string) -> bool` | none | none |
| `phone.parse` | parse (behaviour doc: later phase) | `(value: string) -> string` | none | `invalid_input` |

The later-phase rows are listed so the set is complete. R6 and R7 state the rules they need.

## Normalisation

- C-NORM-1, C-NORM-4, C-NORM-7 and C-NORM-8 apply. C-NORM-2 (trim) applies first.
- Separators (C-NORM-3, convention, DEC-11): `(`, `)`, `-` and ASCII space, at any position, any number of times. The catalog list in C-NORM-3 also includes `+`. We do not remove `+` as a separator (see R2 and Open point 2).
- Alphabet: ASCII digits `0`-`9` only. No letters.
- Length after normalisation: 10 digits (fixed) or 11 digits (mobile). No padding.
- Canonical form (C-NORM-6): DDD followed by the subscriber number, digits only. `1133333333` (fixed), `11999999999` (mobile).
- Display mask (convention): `DD NNNN-NNNN` for fixed, `DD NNNNN-NNNN` for mobile. The report shows `11 3333-3333` and `11 99999-9999` as examples. The parenthesised form `(11) 99999-9999` is not in any source we have.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `phone.R1` | After normalisation, the value is 10 digits (fixed) or 11 digits (mobile): a 2-digit DDD and a subscriber number. Any other length is invalid | all | `dr-a11` (8 and 9 digits after DDD), C-NORM-7 | official | report |
| `phone.R2` | Separators are `(`, `)`, `-` and space, any position, any number of times. A `+` is not a separator: it is accepted only as the leading `+55` removed by R9. Any other `+` makes the value invalid for `isValid`, `format` and `parse` | all | C-NORM-3 (see Open point 2) | convention | n/a |
| `phone.R3` | The DDD (first 2 digits of the canonical form) must be one of the 67 codes in the table below | isValid | `dr-a11` (ref 11), `anatel-res-749-2022` | official | report |
| `phone.R4` | Mobile subscriber: 9 digits, first digit `9`. Mobile form is used nationwide since 06/11/2016 | isValid, format, generate | `dr-a11` (date cited to ref 11, a secondary site) | official | report |
| `phone.R5` | Fixed subscriber: 8 digits, first digit `2`, `3`, `4` or `5` | isValid, format | `dr-a11` | official | report |
| `phone.R6` | `isValid` is true when R1, R2 and R3 hold and the subscriber number satisfies R4 (9 digits) or R5 (8 digits). A 10-digit value with a mobile-shaped subscriber, or an 11-digit value with a fixed-shaped subscriber, is invalid. `isValid` does not accept service numbers | isValid | R1-R5; service exclusion is convention | convention | n/a |
| `phone.R7` | Service numbers (later phase, `isValidService`): CNG is 11 digits starting with `0` and covering the prefixes `0300`, `0303`, `0500`, `0800` and `0900`. Utility codes are 3 digits, with possible extension digits. The list of valid utility codes is not in the report | isValidService (later phase) | `anatel-res-749-2022` arts. 27-28, via `dr-a11` (ref 71) | official | report (utility code list: unconfirmed) |
| `phone.R8` | DDD check is always on. `phone.isValid` takes no `mode`. The catalog note says this follows DEC-18. The strict/permissive DDD split in D18 applies to Pix keys only (`pixKey`) | isValid | catalog note `phone.isValid` (DEC-18); summary D18 | convention | n/a |
| `phone.R9` | `removeInternationalDialingCode`: after trimming, a leading `+55` is removed and the rest of the value is returned unchanged (separators kept). A bare `55` is not removed. A value with no `+55` prefix is returned unchanged. If nothing is left after the removal, raise `invalid_input` | removeInternationalDialingCode | `+55` form: `dr-a15` line 464 (E.164). Bare `55` not removed: DDD 55 is in the table (RS) | convention | report (the `+55` form only) |
| `phone.R10` | `format` checks R1 and the subscriber rule (R4 or R5). It does not check R3 (C-SIG-2: shape only). It returns `DD NNNN-NNNN` (fixed) or `DD NNNNN-NNNN` (mobile) | format | C-SIG-2; mask from `dr-a11` examples | convention | report (examples) |
| `phone.R11` | `parse` returns the canonical form (C-NORM-6) of a value that passes the shape checks of R10. It does not check R3 | parse (later phase) | C-SIG-2, C-NORM-6 | convention | n/a |
| `phone.R12` | `generate` returns a valid mobile number: DDD chosen from the 67 codes, subscriber 9 digits starting with `9`. It is canonical unless `formatted: true`. Test data only: a generated number can belong to a real person | generate | C-SIG-5, C-MODE-3, design G9 | convention | n/a |

### The 67 DDDs

Source: `dr-a11` (A11 table, status report). The 27 UFs add up to 67 codes.

| UF | DDDs | Notes from the report |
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
| MS | 67 | 67 covers all 79 MS municipalities (secondary source, ref 78) |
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

Exclusions (A11): the candidates are 11 to 99 (89 codes). Out: every code ending in 0 (20, 30, 40, 50, 60, 70, 80, 90) and the 14 codes 23, 25, 26, 29, 36, 39, 52, 56, 57, 58, 59, 72, 76, 78. 89 - 8 - 14 = 67. Codes outside 11 to 99 (for example `10`) are not DDDs.

## Edge cases

- `""` and `"   "`: `isValid` false; `format` and `parse` raise `invalid_input`. Rule: C-SIG-1 and R1. Convention.
- `"11 3333-3333"`, `"11-99999-9999"`, `"(11) 99999-9999"`: all valid. Separators at any position (R2). Convention.
- `"11/3333-3333"`, `"11.3333.3333"`: `/` and `.` are not separators, so invalid (C-NORM-3, DEC-11). Convention.
- `"+55 11 99999-9999"`: `isValid` false, because `+` is not a separator (R2). `removeInternationalDialingCode` first, then `isValid`, gives true. Convention, see Open point 2.
- `"+1 (2)99999-9999"`: `isValid` false under R2. Literal C-NORM-3 (which removes `+`) gives true, because the digits `12999999999` read as DDD 12 plus a mobile. This is the reason for R2.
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
| `+5510998765432` | isValid | false | R2 | derived | number is the br-validators test value quoted in `dr-a11` (line 464-467). Result derived |
| `10998765432` | isValid | false | R3 | derived | same number, `+55` removed |
| `+55 11 99999-9999` | removeInternationalDialingCode | `11 99999-9999` | R9 | convention | `+55` form: `dr-a15` line 464 |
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

Round-trip properties (C-SIG-3): for every `x` where `parse(x)` succeeds, `parse(format(parse(x))) == parse(x)`, and `isValid(x) == isValid(format(parse(x)))`. `isValid(generate()) == true` for every draw.

## Open points

1. **DEC-18 conflict.** The catalog note on `phone.isValid` says the DDD check is always on and cites DEC-18. Summary D18 says the DDD check is a mode for Pix keys only, with permissive as the default. `spec/DECISIONS.md` is an empty draft, so DEC-18 is not written anywhere. This doc follows the catalog note (R8). Pietro: confirm, and write DEC-18.
2. **`+` against C-NORM-3.** C-NORM-3 lists `+` as a phone separator. Read literally, that makes `+1 (2)99999-9999` valid as a Brazilian mobile. R2 proposes `+` is accepted only as the leading `+55` (R9). This conflicts with C-NORM-3 as written. We did not change the convention. Pietro: pick one, and if R2, amend C-NORM-3 for phone.
3. **Bare `55`.** R9 does not remove a bare `55`, because DDD 55 (RS) is real. Confirm.
4. **Trunk `0` and carrier codes.** Long-distance dialing (`0` plus carrier code plus DDD) is not in any source we have. Such values are invalid today. Pietro: decide whether v1 needs it, and if so, find a source.
5. **`isValid` scope.** R6 makes `isValid` = landline or mobile, and rejects service numbers. This is convention. Confirm.
6. **Display mask.** R10 uses the space form from the report's examples. The parenthesised form `(11) 99999-9999` is common, but no source we have prints it. Pietro: choose the mask. Until then, the mask is convention.
7. **Anatel not read.** `anatel-res-749-2022` is `report`, from A11. The DDD table and the 06/11/2016 date are cited to secondary sites (refs 11 and 78). Options: read Res. 749 from a readable Anatel mirror, or confirm the 67 codes against the `CN` column of `pgcn.zip` once the data is parsed. Until then, the header label `official` rests on the report, and the label is the catalog's (Pietro: keep `official`, or drop to `consensus`).
8. **Utility codes.** R7 gives the structure (3 digits, possible extensions) but not the list of valid codes. Needed before `isValidService` gets a doc.
9. **Res. 777/2025 and 794/2026.** A11 says 777 changes arts. 11, 12 and 21 of Res. 749. We have not checked whether those articles touch R1-R5. Check before freeze.
10. **Source ids.** `anatel-res-755-2022` and `anatel-res-794-2026` are cited but not in `sources.json`. Proposed ids with the same wording as above. Also `sources.json` for `anatel-res-749-2022` should record that the 06/11/2016 date is cited to a secondary site.
11. **generate type.** R12 generates mobile numbers only. Pietro: confirm, or add fixed numbers.
12. **Pix phone keys (not this function).** The report's pattern for Pix phone keys (`^\+55[1-9]{2}9\d{8}$`, `dr-a15` line 464) accepts mobile numbers only. The `pixKey` domain doc must decide that, including D18's mode.
13. **Active numbers.** `isValid` does not check that a number is assigned or active. No source gives a lookup, and none is planned.
