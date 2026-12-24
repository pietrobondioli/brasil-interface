# CNPJ (`cnpj`)

> Catalog (generated, do not edit): family `check-digit-documents` · `cnpj.format` (consensus, read), `cnpj.generate` (consensus, cited), `cnpj.getInfo` (consensus, cited), `cnpj.isValid` (consensus, cited), `cnpj.parse` (consensus, read)
>
> PT-BR is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.

## What it is

The CNPJ (Cadastro Nacional da Pessoa Jurídica) is the Receita Federal number for a legal entity. It has 14 characters: 12 base characters and 2 check digits, shown as `AA.AAA.AAA/AAAA-DD`. Since July 2026 (FAQ Q4) the 12 base characters may be upper-case letters `A`-`Z` as well as digits. The 2 check digits are always digits. Numeric CNPJs are a subset: existing numbers keep their digits and check digits (FAQ Q15).

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `rfb-faq-cnpj-alfa` | Receita Federal, CNPJ Alfanumérico, Dúvidas e Respostas | 1 | Q2 (layout, mask, mod 11), Q4 (start, July 2026), Q14 (ASCII value, weights, `11 − (soma mod 11)`, worked example `12.ABC.345/01DE-35`), Q15 (numeric CNPJs keep digits), Q18 (letters carry no UF or legal-nature meaning), Q23 and Q24 (root 1-8 and branch 9-12 may be alphanumeric; examples `12.345.678/000A-08` and `AA345678/0003-29`) | read | Read by text extraction. It does **not** state the mapping for remainders 0 and 1 as a rule. The example `AA345678/0003-29` does not match its own rule (see Open points 1). The FAQ is a Receita publication, not a normative act (see Open points 3) |
| `in-rfb-2229-2024` | IN RFB 2.229/2024 (alphanumeric CNPJ) | 1 | whole act | cited | Named in `dr-a1` as the normative act (DOU 16/10/2024). Not read by us. Blocks the `official` label until read |
| `dr-a1` | Secondary research compilation (Dec 2026), A1 CPF/CNPJ | 2 | Sections A1/A2 | read | Weights, `ord(c) − 48`, r < 2 → 0, the example `00.000.000/E08G-12` (live 27/07/2026, issued 31/07/2026) and the `6` ↔ `A` observation (R13). Its figures for `AA.345.678/0003` are our own computation and disagree with the FAQ text we read (Open points 1) |

What the sources do **not** settle: the remainder map for r = 0 and r = 1 as an explicit rule (R5, R6), the meaning of the digits in positions 1-8 and 9-12 beyond what Q18, Q23 and Q24 say, whether a branch is the head office today (the FAQ says only that `0001` is the head office when issued), and any rule for all-same digits. Each is an open point below.

Wrong citations, do not re-add: `manual-dv-cnpj.pdf` (not found on the Receita publication pages we reached). The Serpro DV PDF (`calculodvcnpjalfanaumerico.pdf`) is a 2022 print-to-PDF of a calculation sheet. Its text layer reads with `pdftotext` (checked 2026-12-24), but the file is not saved in `spec/evidence`, and nothing in it is cited. The secondary compilation's CNPJ references 1 to 4 rest on blogs and are not Tier 1.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `cnpj.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |
| `cnpj.format` | format | `(value: string) -> string` | none | `invalid_input` |
| `cnpj.parse` | parse | `(value: string) -> string` | none | `invalid_input` |
| `cnpj.generate` | generate | `(options?) -> string` | `formatted: bool = false` | `invalid_argument` (bad option only) |
| `cnpj.getInfo` | inspect | `(value: string) -> record<CnpjInfo>`, where `CnpjInfo = { root: string, branch: string, checkDigits: string }` (field names: DEC-310) | none | `invalid_input`, `invalid_check_digit` |

## Normalisation

- C-NORM-1 to C-NORM-5, C-NORM-7 and C-NORM-8 apply.
- Separators (C-NORM-3): `.`, `/`, `-`, ASCII space.
- Case (C-NORM-5, DEC-13): one global step, run after separators are removed and before any other check. It upper-cases ASCII `a`-`z` in every position, so `12abc34501de35` is the same value as `12ABC34501DE35`. `format` and `parse` return upper case. Only ASCII is folded: other letters stay invalid.
- Alphabet: after the case step, positions 1-12 take `0`-`9` and `A`-`Z` (ASCII 48-57 and 65-90). Positions 13-14 take `0`-`9` only.
- Length: exactly 14 after normalisation. No padding: `"0001"` is not a CNPJ.
- Canonical form: 14 characters, `12ABC34501DE35`.
- Display mask: `AA.AAA.AAA/AAAA-DD`.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `cnpj.R1` | After normalisation the value has 14 characters. Positions 1-12 are each `0`-`9` or `A`-`Z`. Positions 13-14 are `0`-`9` | all | `rfb-faq-cnpj-alfa` Q2; DEC-13 | consensus | read |
| `cnpj.R2` | Separators are `.`, `/`, `-` and space, at any position, any number of times. Any other character makes the value invalid | all | C-NORM-3 | convention | n/a |
| `cnpj.R3` | Lower-case ASCII letters are folded to upper case before any other check (C-NORM-5), so `a`-`z` are accepted and read as `A`-`Z`. A letter outside ASCII is a symbol and makes the value invalid by R2, in any position | all | `rfb-faq-cnpj-alfa` Q2 (upper-case letters); DEC-13; C-NORM-5 | consensus | read |
| `cnpj.R4` | Character value: a digit has its own value (0-9). A letter has its ASCII code minus 48 (`A` = 17 … `Z` = 42) | isValid, generate, getInfo | `rfb-faq-cnpj-alfa` Q14 | consensus | read |
| `cnpj.R5` | DV1 (position 13): weights 5,4,3,2,9,8,7,6,5,4,3,2 on positions 1-12; s1 = Σ(value × weight); r1 = s1 mod 11; DV1 = 0 if r1 is 0 or 1, otherwise DV1 = 11 − r1 | isValid, generate, getInfo | `rfb-faq-cnpj-alfa` Q14 (weights, `11 − (soma mod 11)`); remainder 0 and 1: `dr-a1` (r < 2 → 0) | consensus | read; r < 2: cited |
| `cnpj.R6` | DV2 (position 14): weights 6,5,4,3,2,9,8,7,6,5,4,3,2 on positions 1-13 (DV1 included); s2 = Σ; r2 = s2 mod 11; DV2 = 0 if r2 is 0 or 1, otherwise DV2 = 11 − r2 | isValid, generate, getInfo | `rfb-faq-cnpj-alfa` Q14; remainder 0 and 1: `dr-a1` (r < 2 → 0) | consensus | read; r < 2: cited |
| `cnpj.R7` | A value is valid when R1, R3, R5 and R6 hold (R2 and C-NORM-5 run during normalisation; R4 gives the values used by R5 and R6). Shape and check digits only; there is no UF, date or branch test | isValid | C-SIG-1, C-SIG-2; R1-R6 | consensus | read |
| `cnpj.R8` | When positions 1-12 are all digits, R4 to R6 give the numeric CNPJ check digits. Numeric CNPJs keep their digits and check digits | all | `rfb-faq-cnpj-alfa` Q14, Q15 | consensus | read |
| `cnpj.R9` | `format` returns `AA.AAA.AAA/AAAA-DD` from a value that satisfies R1 and R2. It does not check R5 and R6 (C-SIG-2) | format | `rfb-faq-cnpj-alfa` Q2 (mask); C-SIG-2 | consensus | read |
| `cnpj.R10` | `parse` returns the canonical form of a value that satisfies R1 and R2. It does not check R5 and R6 | parse | C-SIG-2, C-NORM-6 | convention | n/a |
| `cnpj.R11` | `generate` returns a value that satisfies R1, R3, R5 and R6, in canonical form unless `formatted: true`. Test data only: a generated CNPJ can belong to a real company. Positions 1-12 are drawn from `0`-`9` and `A`-`Z` (option (a) of open point 7, which is still open) | generate | C-SIG-5, DEC-6 | convention | n/a |
| `cnpj.R12` | `getInfo` splits a valid value into `root` (positions 1-8), `branch` (positions 9-12) and `checkDigits` (positions 13-14). Root and branch may contain letters. The result has no UF or legal-nature field. A value that fails R1-R3 gives `invalid_input`; a wrong check digit gives `invalid_check_digit` (C-SIG-6) | getInfo | `rfb-faq-cnpj-alfa` Q18, Q23, Q24; C-SIG-6 | consensus | read |
| `cnpj.R13` | Known limit: two characters whose values (R4) differ by a multiple of 11 give the same DV1 and DV2 in any position 1-12, because each weight times 11 is 0 mod 11. The classes are {0,F,Q}, {1,G,R}, {2,H,S}, {3,I,T}, {4,J,U}, {5,K,V}, {6,A,L,W}, {7,B,M,X}, {8,C,N,Y}, {9,D,O,Z}, {E,P} (43 pairs). `isValid` cannot catch a swap inside a class, for example `6` ↔ `A` or `0` ↔ `F` | docs, isValid | `dr-a1` (statement for position 1); arithmetic from R4-R6, checked by script | consensus | cited |

Remainder map for R5 and R6, written in full (no default map is assumed):

| r = s mod 11 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| DV | 0 (`dr-a1`) | 0 (`dr-a1`; FAQ example, Q23/Q24) | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 |

Reading of the map. For r = 2 to 10 the FAQ Q14 formula `11 − (soma mod 11)` gives a single digit. For r = 0 and r = 1 that formula would give 11 or 10, which are not digits, so the FAQ must use another value. `dr-a1` states the numeric rule for both: r < 2 gives 0, so numeric and alphanumeric CNPJs share one routine (and FAQ Q15 says numeric CNPJs keep their check digits). The FAQ example `12.345.678/000A-08` shows r1 = 1 gives 0. No Tier 1 text we read shows r = 0, so the label stays `consensus` (Open points 2).

Worked example (`12.ABC.345/01DE-35`, FAQ Q14):

- Values: `1`=1, `2`=2, `A`=17, `B`=18, `C`=19, `3`=3, `4`=4, `5`=5, `0`=0, `1`=1, `D`=20, `E`=21.
- R5: 1·5 + 2·4 + 17·3 + 18·2 + 19·9 + 3·8 + 4·7 + 5·6 + 0·5 + 1·4 + 20·3 + 21·2 = 459. r1 = 459 mod 11 = 8. DV1 = 11 − 8 = 3.
- R6: 1·6 + 2·5 + 17·4 + 18·3 + 19·2 + 3·9 + 4·8 + 5·7 + 0·6 + 1·5 + 20·4 + 21·3 + 3·2 = 424. r2 = 424 mod 11 = 6. DV2 = 11 − 6 = 5.
- Check digits `35` match: valid.

Worked example on the r = 10 branch (`82.694.276/0001-81`, numeric, derived):

- R5: s1 = 223, r1 = 3, DV1 = 8.
- R6: s2 = 252, r2 = 10, DV2 = 11 − 10 = 1. Check digits `81`: valid.

Worked example on the r = 1 branch (`12.345.678/000A-08`, FAQ Q23/Q24):

- R5: s1 = 254, r1 = 1, DV1 = 0 (map row r = 1).
- R6: s2 = 267, r2 = 3, DV2 = 8. Check digits `08`: valid.

## Edge cases

- `""` and `"   "`: `isValid` false; `format`, `parse` raise `invalid_input` (R1). Convention.
- `"12.ABC.345/01DE-35"`, `"12ABC34501DE35"`, `" 12.ABC.345/01DE-35 "`, `"12ABC.34501DE35"`: all normalise to `12ABC34501DE35`, valid (R2). Convention.
- `"12/ABC/345-01DE35"`: separators are allowed anywhere, so valid. `"12_ABC_345"`: `_` is not a separator, invalid (R2).
- `"12abc34501de35"` (lower case): the same value as `12ABC34501DE35`, so valid (R3, C-NORM-5). `format` and `parse` return `12ABC34501DE35`. Convention (DEC-13).
- `"12abç34501DE35"` (`ç` is not ASCII): not folded, so invalid (R1). Convention (DEC-13).
- `"１２ABC34501DE35"` (fullwidth digit) or Arabic-Indic digits: invalid (C-NORM-4).
- `"12ABC34501DE3"` (13 characters) or `"12ABC34501DE350"` (15): invalid (R1). No padding, no truncation.
- `"12ABC34501DEA5"`: a letter in a check digit position, invalid (R1).
- `"00.344.163/0001-91"`: leading zeros are significant. Valid (R5, R6, derived). Leading zeros matter (C-NORM-1).
- A numeric value passed as a number to a dynamic-language API: `isValid` false, others `invalid_input` (C-NORM-1).
- `"82694276000181"`: numeric, valid (R8). `"82694276000182"`: wrong DV2, invalid (R6).
- `"58421167000106"`: DV1 uses r = 0 (R5, `dr-a1` row): valid.
- All-same base, for example `"00000000000000"` (DV `00`) and `"11111111111180"` (DV `80`): both pass R5 and R6 arithmetically. No source states a rule for CNPJ. Left open (Open points 4).
- `"61679840582060"` and `"A1679840582060"`: both valid, same check digits (R13). They differ only by swapping `6` ↔ `A` at position 1.
- A value longer than 256 characters: `isValid` false without further work (C-NORM-8).
- `"12ABC34501DE35"` with `formatted` not set: `generate` and `parse` use canonical form.

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `12.ABC.345/01DE-35` | isValid | true | R1-R7 | official | `rfb-faq-cnpj-alfa` Q14 (sums 459, 424). Read from the FAQ text |
| `12.345.678/000A-08` | isValid | true | R1-R7 (r1 = 1 → 0) | official | `rfb-faq-cnpj-alfa` Q23/Q24 (read from the FAQ text) |
| `00.000.000/E08G-12` | isValid | true | R5 (r1 = 10 → 1), R6 | secondary | `dr-a1`: real CNPJ, issued 31/07/2026. Not checked against a Tier 1 source |
| `82.694.276/0001-81` | isValid | true | R8, R5 (r1 = 3), R6 (r2 = 10) | derived | computed from R5, R6 |
| `AA.345.678/0003-86` | isValid | true | R1-R7 | derived | computed from R5, R6 (s1 = 366, r1 = 3 → 8; s2 = 412, r2 = 5 → 6). Not labelled official: the printed FAQ shows `29` for this number (Open points 1) |
| `12ABC34501DE35` | parse | `12ABC34501DE35` | R10 | convention | C-NORM-6 |
| `12abc34501de35` | isValid | true | R3 (folds to `12ABC34501DE35`) | convention | DEC-13, C-NORM-5 |
| `12abc34501de35` | parse | `12ABC34501DE35` | R3, R10 | convention | DEC-13, C-NORM-5 |
| `12.ABC.345/01DE-35` | format | `12.ABC.345/01DE-35` | R9 | derived | mask |
| `12ABC34501DE` (12 characters) | format | error `invalid_input` | R1 | convention | C-NORM-7 |
| `12ABC34501DE3` | isValid | false | R1 | convention | C-NORM-7 |
| `12ABC34501DEA5` | isValid | false | R1 | convention | letter in a check digit position |
| `12.ABC.345/01DE-36` | isValid | false | R6 | derived | DV2 must be 5 |
| `12ABC34501DE35` | getInfo | `{ root: "12ABC345", branch: "01DE", checkDigits: "35" }` | R12 | derived | split only; field names: DEC-310 |
| `12ABC34501DE36` | getInfo | error `invalid_check_digit` | C-SIG-6 | convention | n/a |
| `61.679.840/5820-60` and `A1.679.840/5820-60` | isValid | true / true | R13 | derived | computed from R5, R6 (both DV1 = 6, DV2 = 0, r2 = 1 → 0) |
| `58.421.167/0001-06` | isValid | true | R5 (r1 = 0) | derived | computed from R5, R6 with the `dr-a1` row r < 2 → 0 |
| `12ABC345F1DE35` | isValid | true | R13 | derived | known limit: `0` → `F` at position 9 of `12ABC34501DE35` keeps both DVs. Not a must-fail case |
| `00.344.163/0001-91` | isValid | true | R5, R6 (leading zeros) | derived | computed from R5, R6 |
| generated value | generate | 14 characters, `isValid` true | R11 | model | property (oracle), no fixed vector |
| `{formatted: true}` | generate | matches `^[0-9A-Z]{2}\.[0-9A-Z]{3}\.[0-9A-Z]{3}/[0-9A-Z]{4}-[0-9]{2}$` and `isValid` true | R11, R9 | model | property |

Round-trip properties (C-SIG-3): for every `x` with `parse(x)` ok, `parse(format(x)) == parse(x)` and `isValid(format(x)) == isValid(x)`.

## Open points

1. **FAQ example `AA345678/0003-29` (Q23/Q24).** The printed FAQ shows `29`, and the rule gives `86` (s1 = 366, r1 = 3 → 8; s2 = 412, r2 = 5 → 6). The saved FAQ PDF (fetched 2026-12-20) has a text layer: `pdftotext` reads `Ex1: AA345678/0003-29` on page 8 (checked 2026-12-24), and a rendered image of that page shows the same. The secondary compilation says the FAQ prints `86`, and that an earlier `-29` reading "was wrong". The printed page does not support that. Two other examples agree with the rule: `AA345678/000A-29` (Ex2) and `12.345.678/000A-08` (Ex3). Open, and narrower: Ex1 contradicts the formula in the FAQ's own answer to Q14, while Ex2 and Ex3 agree with it. Only Receita can say whether Ex1 is a printing error. Until then: do not use `AA.345.678/0003-86` as an `official` vector, since the FAQ does not print it, and do not use the FAQ `-29` as a test either.
2. **Remainder 0 and 1 map (R5, R6).** `dr-a1` gives r < 2 → 0, the numeric rule, and the FAQ example `12.345.678/000A-08` shows r = 1 → 0. No Tier 1 text we read shows r = 0, which blocks the `official` label. Open: does the IN RFB 2.229/2024 text, or the Receita manual, state the map?
3. **Provenance label.** The FAQ is Tier 1, but it is a Q&A, not a normative act. The normative act is IN RFB 2.229/2024, which we have only as a cited source. Catalog keeps `consensus`. Open: does the FAQ count as `official` for R1-R4, or should the IN be read first?
4. **All-same digits.** No source states a rule for CNPJ. The CPF rule R5 comes from `dr-a1` and does not carry over to CNPJ. Arithmetic accepts `00000000000000` and `11111111111180`. Open: accept all-same digits (no rule), or reject them as CPF R5 does? Not added as a rule until decided.
5. **Branch `0001` and the head office.** The FAQ (Q25) says the suffix 0001 marks the head office when the CNPJ is issued, and that this is not permanent: a branch can later become the head office. `getInfo` does not return a head-office flag, and no source we have says whether a branch is the head office today.
6. **`getInfo` return shape.** Only the positions are sourced (Q23/Q24). The field names `root`, `branch` and `checkDigits` are decided by DEC-310. The meaning of the root and branch digits beyond the FAQ is not claimed here.
7. **`generate` distribution.** Option (a): draw positions 1-12 from the 36 characters `0`-`9` and `A`-`Z`. Option (b): digits only. Both pass `isValid`. We recommend (a), because it is the current rule and a digit-only generator would never test letters. No option is added in v1 (C-SIG-5, DEC-6). Open: which option should `generate` use?
8. **Start date.** FAQ Q4 says "a partir de Julho de 2026" (from July 2026). The 27/07/2026 go-live and 31/07/2026 first issue come from the secondary compilation only (`dr-a1`). `isValid` does not check a date (R7). Open: are letters valid for any date, or is a date gate needed, and if so which?
9. **NT Conjunta 2025.001 (`nfe-ntcj-2025-001`)** is listed in the catalog for `nfeKey`. Its body was not parsed (`sources.json`), so nothing here relies on it.
